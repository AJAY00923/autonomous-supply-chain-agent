# Autonomous Supply Chain Agent

Milestone 1 of an offline-first AI engineering portfolio project. The current version deliberately keeps business-critical planning logic deterministic and does **not** use an LLM yet.

## What works now

- Generates reproducible synthetic data for 100 SKUs, 3 warehouses, 5 suppliers, and 90 days of demand.
- Calculates recent demand, safety stock, reorder point, days of inventory, and stockout risk.
- Selects a supplier with a transparent deterministic score.
- Calculates a capacity-aware, MOQ-aware replenishment quantity and estimated PO cost.
- Returns the decision as validated Pydantic JSON through a CLI.
- Includes unit tests and reproducibility tests.

## Architecture

```mermaid
flowchart LR
    A[Synthetic Data Generator] --> B[CSV Data]
    B --> C[Deterministic Inventory Tools]
    B --> D[Deterministic Supplier Tool]
    C --> E[Replenishment Planner]
    D --> E
    E --> F[Pydantic Decision]
    F --> G[CLI JSON Output]
```

## Setup with uv

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[dev]'
```

## Generate data

```bash
python -m supply_chain_agent.data.generate --output-dir data/generated --seed 42
```

## Run the offline demo

```bash
supply-chain-agent --regenerate --sku SKU-001 --warehouse WH-CHI
```

The output begins with:

```text
OFFLINE DETERMINISTIC DEMO — no LLM used
```

followed by validated JSON.

## Run tests

```bash
pytest
```

## Data integrity

All included data is synthetic. No real company, customer, supplier, or purchase data is used. No real purchase is executed.

## Next milestone

Add SQLite persistence, complete deterministic transfer and validation tools, structured order schemas, and a mock agent orchestration layer before introducing live LLM providers.
