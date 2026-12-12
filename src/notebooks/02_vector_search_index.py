# Databricks notebook source
# MAGIC %md ## 02 · Vector Search endpoint + Delta Sync index (managed embeddings) on the silver table

# COMMAND ----------
# MAGIC %pip install databricks-vectorsearch
# MAGIC %restart_python

# COMMAND ----------
import time

from databricks.vector_search.client import VectorSearchClient

dbutils.widgets.text("catalog", "policypilot")
dbutils.widgets.text("schema", "core")
dbutils.widgets.text("vs_endpoint", "policypilot-vs")
catalog, schema, endpoint = (dbutils.widgets.get(k) for k in ("catalog", "schema", "vs_endpoint"))
source_table = f"{catalog}.{schema}.policy_chunks"
index_name = f"{catalog}.{schema}.policy_chunks_index"

vsc = VectorSearchClient()
if endpoint not in [e["name"] for e in vsc.list_endpoints().get("endpoints", [])]:
    vsc.create_endpoint(name=endpoint, endpoint_type="STANDARD")
while vsc.get_endpoint(endpoint)["endpoint_status"]["state"] != "ONLINE":
    time.sleep(20)

existing = [i["name"] for i in vsc.list_indexes(endpoint).get("vector_indexes", [])]
if index_name not in existing:
    vsc.create_delta_sync_index(
        endpoint_name=endpoint, index_name=index_name, source_table_name=source_table,
        pipeline_type="TRIGGERED", primary_key="chunk_id", embedding_source_column="content",
        embedding_model_endpoint_name="databricks-gte-large-en",
        columns_to_sync=["chunk_id", "content", "source", "policy_type"])
else:
    vsc.get_index(endpoint, index_name).sync()       # picks up new/changed/deleted chunks via CDF

# COMMAND ----------
idx = vsc.get_index(endpoint, index_name)
idx.wait_until_ready()
print(idx.similarity_search(query_text="waiting period for pre-existing diseases",
                            columns=["source", "content"], num_results=3, query_type="HYBRID"))
