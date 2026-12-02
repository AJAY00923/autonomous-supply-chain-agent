# Offline evaluation and observability

Run from repository root after `uv sync --extra dev --no-editable --reinstall-package autonomous-supply-chain-agent`:

```bash
uv run --no-sync python -m supply_chain_agent.evaluation.runner
uv run --no-sync python -m pytest -v
```

The versioned JSON scenario manifest defines 30 expected outcomes independently of the runner. Cases cover healthy inventory, low inventory, demand spikes, supplier lead-time changes, budget, warehouse capacity, unknown entities, missing data, negative inventory, duplicate requests, transfer selection and two injected failures. Each case loads the same synthetic dataset and uses its own temporary SQLite database; duplicate testing intentionally makes two requests in one case. No demo orders are changed. The manifest hash identifies the exact scenario version, not the dataset version; commit the CSV snapshot alongside it for reproducibility.

Reports in `reports/offline/`: `summary.json`, `results.csv`, `traces.jsonl`. Each trace has a unique ID, input identifiers, selected offline provider, reported tool names, order summary, errors and measured elapsed time. No credentials are collected. Timing includes planning and validation, excludes setup and duplicate pre-request. It varies by machine. It is not model latency.

Decision accuracy = matching expected action (and kind or duplicate identity when specified) / cases. Pass requires expected decision and no detected constraint violations. Constraint violation rate denominator = returned order-bearing cases (including duplicate response), not distinct orders. Checks cover identity, quantity, SKU and warehouse capacity, aggregate reserved budget, purchase MOQ and cost, donor stock, pending approval. They do not establish global optimality, donor safety buffer correctness across competing transfers, service level or stockout avoidance. Two deliberately injected errors are expected: invalid schema is rejected by the evaluator, and a simulated runtime tool failure is caught by the evaluator, not recovered by the production planner. Schema validity denominator includes both errors. Consequently the benchmark can pass despite less than 100% schema validity. These are local regression scenarios, not held-out real-world observations. No live model calls, tokens or inference costs were measured; null means unavailable. The benchmark does not measure individual tool latency or true tool success, nor live prompt regression. The scenario manifest is a regression baseline, not a prompt registry. Conflicting warehouse demands and broader multi-order tests remain future work.

The runner exits nonzero on regression. The negative-control test confirms a wrong expectation is detected. The API metrics remain order counts; these reports are offline. Structured trace records are evaluation-level, not production API tracing.
