# Milestone 2: Offline mock orchestration

Run from the repository root:

```bash
uv run python -m supply_chain_agent.cli.agent plan --sku SKU-005 --warehouse WH-CHI
uv run python -m supply_chain_agent.cli.agent orders
uv run python -m supply_chain_agent.cli.agent approve ORDER_ID
uv run pytest -v
```

Use `reject ORDER_ID` instead of approve to release reservations. SQLite persists pending and approved reservations; rejected proposals release reservations. Approval is a simulated state change, not execution or inventory mutation. Use a separate `--db data/demo.sqlite3` before the subcommand for independent experiments.

The deterministic mock compares feasible transfers and supplier offers. Transfer assumptions: $1/unit, two days, donor retains its reorder buffer in on-hand stock. Purchases are rounded to MOQ multiples; capacity and budget include active inbound proposals. Transactions serialize proposal creation to prevent duplicate active SKU/warehouse orders. This is a single snapshot MVP, not a rolling inventory system; approved reservations persist indefinitely. The mock is a fixed Python workflow, not genuine LLM tool calling. No live provider, API, or authentication is implemented yet. Supplier and transfer selection are heuristics, not globally optimal. Do not share a database between different dataset snapshots.

```mermaid
flowchart TD
  A[Request] --> B[Inventory and demand]
  B --> C[Rank suppliers]
  C --> D[Check reorder point]
  D --> E[Compare transfers and purchases]
  E --> F[Budget and capacity checks]
  F --> G[SQLite pending proposal]
  G --> H[Human approval or rejection]
```
