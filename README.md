# P04 · PolicyPilot – Agentic RAG with LangGraph on Azure Databricks

> PolicyPilot: an agentic RAG assistant for insurance policies built end to end on Azure Databricks, from Unity Catalog to a Databricks App.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Tests](https://img.shields.io/badge/tests-offline%20%E2%9C%93-brightgreen)
![Status](https://img.shields.io/badge/status-portfolio%20project-informational)

## Overview

PolicyPilot answers questions about policy PDFs using only governed Databricks services. Documents land in a Unity Catalog volume, flow through Delta bronze and silver tables, and are indexed by Vector Search with managed embeddings. A LangGraph agent routes, retrieves, grades and answers through a model serving endpoint governed by AI Gateway (rate limits, PII guardrails, usage tracking). Infrastructure is Terraform, and the workloads ship as Databricks Asset Bundles through GitHub Actions with OIDC.

## Architecture

```mermaid
flowchart LR
    PDF["Policy PDFs"] --> VOL["UC Volume"] --> BR[("Delta bronze")] --> SV[("Delta silver<br/>CDF on")] --> VS[("Vector Search<br/>Delta Sync index")]
    U["User"] --> APP["Databricks App<br/>Streamlit"] --> AG["LangGraph agent<br/>route → retrieve → grade → answer"]
    VS --> AG
    AG --> GW["AI Gateway<br/>rate limits, PII, usage"] --> LLM["Serving endpoint"]
    TF["Terraform"] -.-> WS["Azure Databricks workspace"]
    CI["GitHub Actions OIDC<br/>Asset Bundles"] -.-> APP
```

## Highlights

- Unity Catalog governance: catalog, schema, volume and grants created by a setup notebook
- Medallion ingestion into Delta with Change Data Feed feeding a Vector Search Delta Sync index
- LangGraph agent with routing, retrieval grading and answer generation
- AI Gateway on the serving endpoint: rate limits, PII guardrails, usage tracking and inference tables
- Terraform for Azure resources; Databricks Asset Bundles deployed by GitHub Actions with OIDC

## Tech stack

| Area | Tools |
|---|---|
| Platform | Azure Databricks, Unity Catalog, Delta Lake |
| Retrieval | Databricks Vector Search (hybrid) |
| Orchestration | LangGraph, databricks-langchain |
| Governance | AI Gateway, inference tables |
| App | Databricks Apps (Streamlit) |
| IaC / CI | Terraform, Asset Bundles, GitHub Actions OIDC |

## Repository layout

| Path | Purpose |
|---|---|
| `infra/main.tf` | Resource group, Premium workspace, ADLS and access connector |
| `databricks.yml`, `resources/` | Asset Bundle with the pipeline job and the app |
| `src/notebooks/` | UC setup → bronze/silver ingest → vector index → AI Gateway |
| `app/` | LangGraph agent and Streamlit Databricks App |
| `.github/workflows/` | Bundle deploy with OIDC |
| `libs/aicommon/` | Shared library (see below) |
| `tests/` | Offline agent tests |

## Quick start

Requires Python 3.11+ and the Databricks CLI.

```bash
cd infra && terraform init && terraform apply          # RG, Premium workspace, ADLS + access connector
# In the workspace: attach a Unity Catalog metastore using the outputs (Account console)
cd .. && databricks auth login --host <workspace_url>
databricks bundle validate -t dev && databricks bundle deploy -t dev
databricks fs cp ./sample_pdfs/ dbfs:/Volumes/policypilot/core/raw_policies/ --recursive   # name files health__x.pdf etc.
databricks bundle run -t dev policypilot_pipeline     # UC setup → ingest → vector index → AI Gateway
databricks bundle run -t dev policypilot_app          # starts the Databricks App
python -m pytest -q tests                              # offline agent tests
# Clean up: databricks bundle destroy -t dev; delete the VS endpoint; terraform destroy
```

## Tests

The test suite runs fully offline with fake LLMs and in-memory stores, so no API keys or cloud resources are needed.

```bash
make install && make test
```

## Shared library

`libs/aicommon/` is a small shared package used across the series: typed settings, an LLM factory (`LLM_PROVIDER` = `openai`, `vertex`, `databricks` or `litellm`), guardrails, a hash-chained audit log, chunking helpers and Qdrant utilities.

## About

Part of a 13-project series of end-to-end GenAI systems built by [@rsreddy-chereddy](https://github.com/rsreddy-chereddy), following Krish Naik Academy course outlines. All sample data is synthetic.
