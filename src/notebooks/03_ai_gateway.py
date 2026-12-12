# Databricks notebook source
# MAGIC %md ## 03 · Governed LLM endpoint: Unity AI Gateway (rate limits, guardrails, usage + inference tables)

# COMMAND ----------
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import (
    AiGatewayConfig, AiGatewayGuardrailParameters, AiGatewayGuardrailPiiBehavior,
    AiGatewayGuardrailPiiBehaviorBehavior, AiGatewayGuardrails, AiGatewayInferenceTableConfig,
    AiGatewayRateLimit, AiGatewayRateLimitKey, AiGatewayRateLimitRenewalPeriod, AiGatewayUsageTrackingConfig,
    EndpointCoreConfigInput, ServedEntityInput)

dbutils.widgets.text("catalog", "policypilot")
dbutils.widgets.text("schema", "core")
dbutils.widgets.text("llm_endpoint", "policypilot-llm")
catalog, schema, name = (dbutils.widgets.get(k) for k in ("catalog", "schema", "llm_endpoint"))
w = WorkspaceClient()

# Route to a Foundation Model API (pay-per-token) model; swap for an external model (Azure OpenAI) if preferred
served = [ServedEntityInput(entity_name="system.ai.databricks-meta-llama-3-3-70b-instruct",
                            entity_version="1", min_provisioned_throughput=0, max_provisioned_throughput=0,
                            scale_to_zero_enabled=True)]
if name not in [e.name for e in w.serving_endpoints.list()]:
    w.serving_endpoints.create_and_wait(name=name, config=EndpointCoreConfigInput(name=name, served_entities=served))

w.serving_endpoints.put_ai_gateway(
    name=name,
    usage_tracking_config=AiGatewayUsageTrackingConfig(enabled=True),
    inference_table_config=AiGatewayInferenceTableConfig(enabled=True, catalog_name=catalog,
                                                         schema_name=schema, table_name_prefix="llm"),
    rate_limits=[AiGatewayRateLimit(calls=60, key=AiGatewayRateLimitKey.USER,
                                    renewal_period=AiGatewayRateLimitRenewalPeriod.MINUTE)],
    guardrails=AiGatewayGuardrails(
        input=AiGatewayGuardrailParameters(
            safety=True, invalid_keywords=["password", "cvv"],
            pii=AiGatewayGuardrailPiiBehavior(behavior=AiGatewayGuardrailPiiBehaviorBehavior.BLOCK)),
        output=AiGatewayGuardrailParameters(
            safety=True, pii=AiGatewayGuardrailPiiBehavior(behavior=AiGatewayGuardrailPiiBehaviorBehavior.MASK))),
)
print("AI Gateway configured; payloads land in", f"{catalog}.{schema}.llm_payload")
