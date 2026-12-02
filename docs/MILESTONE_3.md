# Milestone 3 — REST API

Install with `uv sync --extra dev --no-editable --reinstall-package autonomous-supply-chain-agent` and run `uv run --no-sync python -m uvicorn supply_chain_agent.api.main:app --host 127.0.0.1 --port 8000` from the repository root. Open http://127.0.0.1:8000/docs.

The API loads a synthetic snapshot on startup and shares the CLI's SQLite order store by default. Set `SUPPLY_CHAIN_DB=data/api-demo.sqlite3` for an independent demo. Set `SUPPLY_CHAIN_DATA_DIR` to override the input directory. Restart to reload data.

```bash
curl http://127.0.0.1:8000/health
curl 'http://127.0.0.1:8000/inventory?sku=SKU-001&warehouse=WH-CHI'
curl 'http://127.0.0.1:8000/suppliers?sku=SKU-005'
curl -X POST http://127.0.0.1:8000/plan -H 'Content-Type: application/json' -d '{"sku":"SKU-005","warehouse":"WH-CHI"}'
curl http://127.0.0.1:8000/orders
curl -X POST http://127.0.0.1:8000/orders/ORDER_ID/approve
curl http://127.0.0.1:8000/metrics
```

Replace ORDER_ID with the actual returned identifier. Rejection uses the same path ending in `/reject`. Invalid request bodies return 422, missing order IDs return 404, and already-decided orders return 409. Valid planning requests with business-rule failures return HTTP 200 with action `blocked`. Metrics are current database counts and active estimated order cost, not model evaluation metrics.

Run `uv run --no-sync python -m pytest -v`. API integration tests use isolated temporary databases. This is a local offline mock demo, not an authenticated production service; do not expose it publicly. Approval changes simulated order status only. No live LLM requests or real purchases occur.
