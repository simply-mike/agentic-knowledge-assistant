# Agentic Knowledge Assistant

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![uv locked](https://img.shields.io/badge/uv-locked-6E56CF?style=flat-square&logo=uv&logoColor=white)
![Ruff 0.17.7](https://img.shields.io/badge/Ruff-0.17.7-316DCA?style=flat-square&logo=ruff&logoColor=white)
![FastAPI 0.142.2](https://img.shields.io/badge/FastAPI-0.142.2-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph 1.2.13](https://img.shields.io/badge/LangGraph-1.2.13-1C3C3C?style=flat-square&logo=langgraph&logoColor=white)

## Overview

Local retrieval-augmented generation (RAG) demo for cloud platform operations.
FastAPI exposes a LangGraph workflow that answers with citations from PostgreSQL
and pgvector or calls a mock metrics API and a read-only SQL tool.

## Quick start

Requires Python 3.12, uv, Docker, and Docker Compose. Run these commands
from the repository root. If you have the Compose plugin, use
`docker compose` in place of `docker-compose`.

```bash
uv sync --locked
cp .env.example .env
docker-compose up -d --wait postgres
uv run --locked python -m app.db.init_db
uv run --locked python -m app.ingestion.pipeline --path data/synthetic
uv run --locked python -m app.ingestion.pipeline --path data/raw/public_mws
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000
```

From another terminal, run `curl -fsS http://localhost:8000/health` to check
both services. Stop PostgreSQL with `docker-compose down`.

### Full Compose stack

To run the API inside Docker, use `make up`, then run `make init-db`
and `make ingest` from another terminal. With the Compose plugin, pass
`COMPOSE='docker compose'` to each Compose-backed Make command.

Published GitHub releases build the API image at
`ghcr.io/simply-mike/agentic-knowledge-assistant` with the release tag.

## Usage

```bash
curl -fsS http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"demo_user","role":"developer","message":"How do I configure Kafka ingestion?"}'
```

The response includes `answer`, `sources`, `tool_calls`, and `trace_id`. The available
roles are `guest`, `developer`, `data_analyst`, and `admin`. The request role drives
a demo metadata filter. Real authentication would require a trusted identity provider.

The walkthrough covers document retrieval, mock metrics, read-only SQL over demo
`pipeline_runs` rows, and a guest request for a restricted document. Print the requests or run them against the local stack.

```bash
make demo-walkthrough
uv run --locked python scripts/demo_walkthrough.py --execute
```

## Configuration

The default configuration uses deterministic embeddings and extractive answers.
Set `OPENAI_API_KEY` and the embedding settings in [`.env.example`](.env.example)
to use an OpenAI-compatible embedding endpoint. The bundled corpus combines summaries of
public MWS documentation with fictional internal documents. The project is unaffiliated
with MTS or MWS, and the metrics and SQL data are synthetic.

## Checks

Container checks and evaluation use the Compose stack. Initialize and ingest the corpus before running evaluation.

```bash
uv run --locked ruff check
make test-local
uv run --locked pytest -q
make test-docker
make eval
```

`make eval` compares baseline retrieval with the agent workflow on a small regression
dataset covering source hits, citations, permissions, tool calls, and refusals.
`make audit` runs Bandit and a dependency audit.

## Project structure

| Path | Purpose |
| --- | --- |
| [`src/app/`](src/app/) | API, ingestion, retrieval, role policies, and agent workflow |
| [`data/raw/public_mws/`](data/raw/public_mws/) | Summaries of public MWS documentation |
| [`data/synthetic/`](data/synthetic/) | Fictional internal documents |
| [`data/eval/questions.yaml`](data/eval/questions.yaml) | Regression questions and expected behavior |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Demo walkthrough, smoke checks, and tests |
