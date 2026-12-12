# Databricks notebook source
# MAGIC %md ## 01 · Ingest PDFs from a UC Volume → bronze (raw text) → silver (chunks, CDF on for Delta Sync)

# COMMAND ----------
# MAGIC %pip install pypdf langchain-text-splitters
# MAGIC %restart_python

# COMMAND ----------
import io

from pyspark.sql import functions as F
from pyspark.sql.types import ArrayType, StringType, StructField, StructType

dbutils.widgets.text("catalog", "policypilot")
dbutils.widgets.text("schema", "core")
catalog, schema = dbutils.widgets.get("catalog"), dbutils.widgets.get("schema")
volume = f"/Volumes/{catalog}/{schema}/raw_policies"

# COMMAND ----------
# Bronze: one row per file with extracted text (binaryFile reader keeps path + modification time)
@F.udf(StringType())
def pdf_to_text(content):
    from pypdf import PdfReader
    try:
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(content)).pages)
    except Exception as e:
        return f"__PARSE_ERROR__ {e}"

bronze = (spark.read.format("binaryFile").option("pathGlobFilter", "*.pdf").load(volume)
          .select(F.col("path"), F.col("modificationTime").alias("modified_at"),
                  pdf_to_text("content").alias("text"))
          .withColumn("policy_type", F.regexp_extract("path", r"/([a-z_]+)__", 1)))  # e.g. health__xyz.pdf
bronze.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{catalog}.{schema}.policy_docs_bronze")

# COMMAND ----------
# Silver: chunks with a stable primary key (required by the Delta Sync vector index)
chunk_schema = ArrayType(StructType([StructField("chunk_id", StringType()), StructField("content", StringType())]))

@F.udf(chunk_schema)
def chunk(path, text):
    import hashlib
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    sp = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    return [(hashlib.md5(f"{path}-{i}".encode()).hexdigest(), c) for i, c in enumerate(sp.split_text(text or ""))]

silver = (spark.table(f"{catalog}.{schema}.policy_docs_bronze")
          .filter(~F.col("text").startswith("__PARSE_ERROR__"))
          .select("path", "policy_type", F.explode(chunk("path", "text")).alias("c"))
          .select(F.col("c.chunk_id").alias("chunk_id"), F.col("c.content").alias("content"),
                  F.element_at(F.split("path", "/"), -1).alias("source"), "policy_type"))

silver_table = f"{catalog}.{schema}.policy_chunks"
spark.sql(f"""CREATE TABLE IF NOT EXISTS {silver_table}
              (chunk_id STRING NOT NULL, content STRING, source STRING, policy_type STRING)
              TBLPROPERTIES (delta.enableChangeDataFeed = true)""")
silver.createOrReplaceTempView("new_chunks")
spark.sql(f"""MERGE INTO {silver_table} t USING new_chunks s ON t.chunk_id = s.chunk_id
              WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *
              WHEN NOT MATCHED BY SOURCE THEN DELETE""")
display(spark.table(silver_table).groupBy("source").count())
