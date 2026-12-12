# Databricks notebook source
# MAGIC %md ## 00 · Unity Catalog setup: catalog, schema, volume, grants (data governance)

# COMMAND ----------
dbutils.widgets.text("catalog", "policypilot")
dbutils.widgets.text("schema", "core")
catalog, schema = dbutils.widgets.get("catalog"), dbutils.widgets.get("schema")

spark.sql(f"CREATE CATALOG IF NOT EXISTS {catalog}")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.{schema}.raw_policies")

# Least privilege: analysts read the curated tables, the app's service principal reads the index only
spark.sql(f"GRANT USE CATALOG ON CATALOG {catalog} TO `policy-analysts`")
spark.sql(f"GRANT USE SCHEMA, SELECT ON SCHEMA {catalog}.{schema} TO `policy-analysts`")
spark.sql(f"GRANT READ VOLUME, WRITE VOLUME ON VOLUME {catalog}.{schema}.raw_policies TO `policy-data-engineers`")
print(f"Upload PDFs to /Volumes/{catalog}/{schema}/raw_policies/")
