# Agentic Knowledge Assistant

## Overview

Local retrieval-augmented generation (RAG) demo for cloud platform operations.
FastAPI exposes a LangGraph workflow that answers with citations from PostgreSQL
and pgvector or calls a mock metrics API and a read-only SQL tool.

## Quick start

Requires Docker, Docker Compose, and Make. Run these commands from the repository root.
The Makefile uses `docker-compose` by default. If you have the Docker Compose plugin,
pass `COMPOSE='docker compose'` to each Compose-backed Make command below.

```bash
cp .env.example .env
make up
```

Once the stack starts, initialize the database and ingest the demo corpus from another
terminal.

```bash
make init-db
make ingest
curl -fsS http://localhost:8000/health
```

A healthy stack returns `{"service":"ok","database":"ok"}`. Stop it with `make down`.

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
`pipeline_runs` rows, and a guest request for a restricted document. With `uv`
installed, you can print the requests or run them against the local stack.

```bash
uv sync --locked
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

Local checks use Python 3.11 via `uv`. Container checks and evaluation use the Compose
stack. Initialize and ingest the corpus before running evaluation.

```bash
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
| [`app/`](app/) | API, ingestion, retrieval, role policies, and agent workflow |
| [`data/raw/public_mws/`](data/raw/public_mws/) | Summaries of public MWS documentation |
| [`data/synthetic/`](data/synthetic/) | Fictional internal documents |
| [`data/eval/questions.yaml`](data/eval/questions.yaml) | Regression questions and expected behavior |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Demo walkthrough, smoke checks, and tests |
