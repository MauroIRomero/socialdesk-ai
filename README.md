# SocialDesk AI

An AI-assisted engineering toolkit for a social media SaaS: grounded Q&A over technical documentation, LLM-generated post drafts with guardrails, and an agent that prepares dependency migration plans for React projects.

## Features

- **Post drafts**: structured LLM output (schema-enforced), guardrails, human review workflow, streaming (FastAPI, Pydantic, SQLite).
- **Documentation assistant (RAG)**: answers questions over the public React and Storybook docs with cited sources (Chroma, heading-aware chunking, query translation, distance threshold).
- **Migration agent**: hand-written tool-calling loop that inspects a project's `package.json`, checks versions against the npm registry, consults the docs, and proposes a migration plan that a human approves before anything is saved. Tools are also exposed through an MCP server.
- Docker Compose setup and a minimal React UI: planned.

## Requirements

- Python 3.13 (pinned in `.python-version`) and [`uv`](https://docs.astral.sh/uv/).
- A Google AI Studio API key (the Gemini free tier is enough).

## Getting started

```powershell
uv sync
copy .env.example .env   # fill in GEMINI_API_KEY and LLM_MODEL
```

All other settings (thresholds, `k`, retries) live in `app/config.py`. Never commit `.env`.

### API

```powershell
uv run uvicorn app.main:app --reload
```

| Method | Path                              | Purpose                         |
| ------ | --------------------------------- | ------------------------------- |
| GET    | `/health`                         | health check                    |
| POST   | `/posts/draft`                    | generate a guarded draft        |
| GET    | `/posts/draft/stream`             | stream a draft (SSE)            |
| GET    | `/posts/{id}`                     | fetch a draft                   |
| POST   | `/posts/{id}/approve` · `/reject` | human review                    |
| POST   | `/ask`                            | ask the documentation assistant |

### Documentation index

The source docs go in `data/raw/` (git-ignored):

```powershell
git clone --depth 1 https://github.com/reactjs/react.dev data/raw/react.dev
git clone --depth 1 https://github.com/storybookjs/storybook data/raw/storybook
uv run python -m scripts.ingest
```

### Migration agent

Sample projects live in `data/agent/fixtures/`.

```powershell
uv run python -m scripts.agent_run legacy_a          # local tools
uv run python -m scripts.agent_run legacy_a --mcp    # tools over MCP (stdio)
```

Robustness checks:

```powershell
uv run python -m scripts.agent_attack legacy_d 5     # prompt injection in third-party data
uv run python -m scripts.agent_faults caida legacy_a # registry outage (also: lenta, intermitente)
```

`scripts/agent_pydantic.py` is an alternative implementation on top of Pydantic AI, kept for comparison.

### Tests

```powershell
uv run pytest -q
```

## Project layout

```
app/          API, LLM client, guardrails, resilience
app/rag/      chunking, indexing, retrieval
app/agent/    agent loop, tools, MCP server and client
scripts/      ingestion, evaluations, agent runs and fault injection
data/         evaluation data and sample projects
tests/        automated tests
BITACORA.md   engineering log with measurements and decisions (Spanish)
```

## Measured results

- Structured output: JSON requested only in the prompt was valid in 0/30 cases; with a response schema, 30/30.
- Draft guardrails: invalid drafts dropped from 27/30 to 5/30.
- RAG: translating the question to English raised Spanish hit@6 from 60% to 100% and removed false rejections; the final distance threshold is 1.2.
- Agent: a version gate blocks versions the model has not verified against npm (it caught an invented `react-redux` version), no-op plans are rejected, and a circuit breaker stops runs after consecutive registry failures (22,023 → 2,062 tokens in an outage). In prompt-injection tests on third-party data, 0 of 5 runs obeyed the injected instruction.

Details, context and caveats for each number are in `BITACORA.md`.

## Known limitations

- The agent does not check `peerDependencies`, so a plan can keep packages built for a different React major version.
- The circuit breaker counts consecutive failures and does not detect an intermittent failure rate.
- With the same prompt, the agent can choose different migration strategies across runs.
- The documentation index covers React and Storybook only.

## Roadmap

Docker Compose, a minimal React UI, and CI. Agent design decisions and evaluation results: `app/agent/README.md`.
