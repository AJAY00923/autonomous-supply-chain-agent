# Autonomous Supply Chain Agent

An offline-first AI engineering portfolio project for inventory replenishment, supplier selection, warehouse transfers and human-approved procurement. Deterministic Python tools own business calculations; optional OpenAI and Anthropic adapters coordinate scoped tools. All data and transactions are synthetic and simulated.

## Business problem

A multi-warehouse distributor needs to identify replenishment requirements, compare supplier offers and available donor inventory, respect budget and capacity constraints, and avoid duplicate orders. The application demonstrates a bounded planning workflow rather than a production ERP or globally optimal supply-chain solver.

## Architecture

```mermaid
flowchart TD
    A[CLI or REST request] --> B[Offline planner]
    L[Optional live CLI] --> P[OpenAI or Anthropic adapter]
    P --> T[Scoped inventory and supplier reads]
    T --> P
    P --> B
    B --> D[Deterministic forecasting and procurement tools]
    D --> G[Business guardrails]
    G --> S[(SQLite proposals)]
    S --> H[Human approval or rejection]
    E[Versioned evaluation scenarios] --> B
    E --> R[CSV JSON and JSONL reports]
```

Python 3.12/3.13, pandas, NumPy, Pydantic, SQLite, FastAPI, Uvicorn, HTTPX, pytest, uv, Docker and GitHub Actions. The live tool loop uses provider-native HTTP formats rather than an agent framework.

## Quick start — no API key required

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run from the repository root. The checked-in CSV snapshot is ready to use.

```bash
git clone https://github.com/AJAY00923/autonomous-supply-chain-agent.git
cd autonomous-supply-chain-agent
uv sync --locked --python 3.12 --extra dev --no-editable
uv run --no-sync python -c 'import supply_chain_agent; print(supply_chain_agent.__file__)'
uv run --no-sync python -m pytest -v
uv run --no-sync supply-chain-agent --sku SKU-001 --warehouse WH-CHI
uv run --no-sync python -m supply_chain_agent.cli.agent --db data/readme-demo.sqlite3 plan --sku SKU-005 --warehouse WH-CHI
```

The non-editable installation is intentional: it avoids an editable-import issue observed during local development. After modifying source, rebuild with `uv sync --extra dev --no-editable --reinstall-package autonomous-supply-chain-agent`. Use `uv run --no-sync` to preserve this installation mode.

### Example result

On the seed-42 snapshot, the CLI returns a validated pending purchase proposal for SKU-005 at WH-CHI: supplier SUP-01, 325 units, estimated cost $13,318.50. The order ID and expected arrival date vary with execution. Repeating the request returns the active order instead of creating a duplicate. SKU-001 returns `no_order`.

```bash
uv run --no-sync python -m supply_chain_agent.cli.agent --db data/readme-demo.sqlite3 orders
# Replace ORDER_ID with the returned UUID
uv run --no-sync python -m supply_chain_agent.cli.agent --db data/readme-demo.sqlite3 approve ORDER_ID
```

Approval changes simulated state only; it does not execute procurement or mutate inventory.

## REST API

```bash
SUPPLY_CHAIN_DB=data/api-readme.sqlite3 uv run --no-sync python -m uvicorn supply_chain_agent.api.main:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs). In a second terminal:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/plan -H 'Content-Type: application/json' -d '{"sku":"SKU-005","warehouse":"WH-CHI"}'
curl http://127.0.0.1:8000/orders
# Replace ORDER_ID with the returned UUID
curl -X POST http://127.0.0.1:8000/orders/ORDER_ID/approve
curl http://127.0.0.1:8000/metrics
```

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Check application and database |
| GET | `/inventory` | Filter by `sku` and `warehouse` |
| GET | `/suppliers` | Filter by `sku` |
| POST | `/plan` | Create or retrieve a validated proposal |
| GET | `/orders` | List proposals |
| POST | `/orders/{order_id}/approve` | Simulated approval |
| POST | `/orders/{order_id}/reject` | Reject and release reservations |
| GET | `/metrics` | Current order counts and active estimated cost |

Invalid request bodies return 422, missing order IDs 404, and invalid approval transitions 409. Business-rule blocks return a structured decision with HTTP 200. REST endpoints currently use offline orchestration only. See [API details](docs/MILESTONE_3.md).

## Optional live LLM mode

No credentials are required for the default offline mode or automated tests. Provider adapters implement OpenAI Chat Completions and Anthropic Messages tool protocols, bounded rounds, argument validation, token accounting, prompt hashing and labeled offline fallback. Provider protocol tests use simulated HTTP responses; **actual live inference has not been verified or benchmarked**.

```bash
uv run --no-sync python -m supply_chain_agent.llm.live --sku SKU-005 --warehouse WH-CHI
```

For optional paid or account-enabled inference, securely set `OPENAI_API_KEY` and `OPENAI_MODEL`, or `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL`, in the shell. Choose a tool-capable model available to the account. Never commit keys. `.env.example` documents variables; the CLI does not automatically load `.env` files.

```bash
uv run --no-sync python -m supply_chain_agent.llm.live --provider openai --sku SKU-005 --warehouse WH-CHI --db data/openai-demo.sqlite3
uv run --no-sync python -m supply_chain_agent.llm.live --provider anthropic --sku SKU-005 --warehouse WH-CHI --db data/anthropic-demo.sqlite3
```

Optional provider-specific `*_INPUT_USD_PER_MILLION` and `*_OUTPUT_USD_PER_MILLION` variables enable estimated costs using configured rates. No hard spending cap is implemented. The model cannot choose arbitrary quantities, supplier IDs or approvals; the typed deterministic plan is authoritative. Free-form model commentary is untrusted. See [provider protocol and limitations](docs/MILESTONE_5.md).

## Evaluation and observability

```bash
uv run --no-sync python -m supply_chain_agent.evaluation.runner
```

Measured offline regression run on Apple M4 Pro (December 1, 2026):

| Metric | Result |
|---|---:|
| Expected scenario outcomes | 30/30 |
| Decision match rate | 100% |
| Structured output validity | 28/30 (93.33%) |
| Detected constraint violations | 0/13 order-bearing cases |
| Mean local execution duration | 4.15 ms |
| Live LLM requests | 0 |
| Live inference cost / token usage | Not measured |

Two deliberate failure-injection cases explain the schema validity result: the evaluator detects invalid output and a simulated tool failure. The suite is a designed synthetic regression baseline, not a held-out dataset or a live-model accuracy benchmark. Constraint checks are limited to implemented checks. Timing varies across machines and excludes setup. Reports record actual results and include scenario hashes, run IDs and execution timing. See [evaluation methodology](docs/MILESTONE_4.md), [summary](reports/offline/summary.json), [case results](reports/offline/results.csv) and [traces](reports/offline/traces.jsonl). Optional provider traces include tool timings and token counts; API metrics are operational counts, not model-quality metrics.

## Docker and CI

With Docker running and port 8000 free:

```bash
docker compose up --build -d
docker compose ps
curl --fail http://127.0.0.1:8000/health
python3 scripts/smoke_api.py
docker compose down
```

The smoke test requires a fresh database and creates one simulated approved order. Compose preserves the SQLite volume on shutdown. GitHub Actions is configured to install locked dependencies, verify package imports, run tests and evaluations, and build and smoke-test the container. Check the actual Actions run for status; configuration alone does not establish a passing build. See [deployment notes](docs/MILESTONE_6.md).

## Repository structure

```text
src/supply_chain_agent/
  data/         Synthetic generator and CSV loader
  domain/       Pydantic models
  tools/        Inventory and procurement calculations
  agent/        Planner and SQLite store
  cli/          Deterministic and mock command-line entry points
  api/          FastAPI service
  evaluation/  Scenario runner and reporting
  llm/         Optional provider adapters and bounded tool loop
 tests/         Unit and integration tests
 data/generated/  Synthetic CSV snapshot
 evaluations/   Versioned scenario manifest
 reports/       Executed offline reports and optional provider traces
 docs/          Architecture and milestone design notes
 scripts/       HTTP smoke test
 .github/       CI workflow
```

## Data and engineering decisions

The seed-42 dataset contains 100 SKUs, 3 warehouses, 5 suppliers and 27,000 daily demand records (90 days per SKU/warehouse pair). To regenerate: `uv run --no-sync python -m supply_chain_agent.data.generate --output-dir data/generated --seed 42`. Dates depend on the execution date. Retain the committed snapshot for regression comparisons and do not reuse databases across changed snapshots.

Recent mean demand drives the baseline forecast, a reliability-adjusted heuristic determines safety stock, and lead-time demand plus safety stock determines the reorder point. Supplier ranking balances reliability, cost and lead time; MOQ, available capacity and budget constrain purchase quantities. SQLite transactions serialize proposal creation and preserve pending/approved reservations. See [architecture and calculations](docs/ARCHITECTURE.md).

## Limitations and next steps

- Synthetic snapshots only; no ERP integration, rolling inventory mutations, real purchasing or production deployment.
- Heuristic planning rather than global optimization; arrival timing, partial replenishment and conflicting demand need deeper validation. Transfer costs and lead times are assumptions.
- Local unauthenticated API; do not expose publicly. Approval is a status transition, not authenticated authorization.
- Live inference is CLI-only and unverified; no live benchmark, cross-provider failover, automatic retries, hard dollar cap or independently fact-checked model commentary.
- Offline scenario coverage is limited; true per-tool offline tracing and live prompt regression remain future work.
- Dependency deprecation warnings and editable-installation behavior remain known development issues.
- Docker and CI configuration require actual build/run evidence before claiming successful deployment.

Future work: broader multi-order scenarios, stronger arrival-aware inventory models, provider benchmarking, authenticated approvals, persistent inventory events and production observability.
