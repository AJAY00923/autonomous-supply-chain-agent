# Milestone 5: provider-native tool calling

This CLI is an explicit request to plan one SKU at one warehouse. The natural-language request provides context, not authorization or arbitrary command execution. Model text is untrusted commentary; the typed deterministic plan is authoritative. The model cannot choose arbitrary SKU/warehouse arguments, quantities, suppliers, or approval status. All proposals remain simulated and pending approval. The existing planner and REST API remain unchanged; the live provider is currently exposed via a separate CLI.

The provider adapter uses HTTPX against the OpenAI Chat Completions and Anthropic Messages endpoints. The model selects tools, the application validates and executes the calls, and tool results are returned in the provider's native message format. Inventory and supplier reads must succeed before the model can call the planning tool. The planner runs at most once per execution, and repeated calls reuse its result. The outer provider field describes the orchestration mode; the nested plan retains its existing offline_mock label because its calculations are deterministic. Model commentary is not fact-checked and is not used to execute orders.

## Usage

From the repository root:

```bash
uv sync --extra dev --no-editable --reinstall-package autonomous-supply-chain-agent
uv run --no-sync python -m supply_chain_agent.llm.live --sku SKU-005 --warehouse WH-CHI
```

For real inference, set OPENAI_API_KEY and OPENAI_MODEL or ANTHROPIC_API_KEY and ANTHROPIC_MODEL in your environment. Use a tool-capable model ID available to your account. Do not commit keys. The .env.example lists supported variables; the CLI reads environment variables and does not automatically load .env files.

```bash
uv run --no-sync python -m supply_chain_agent.llm.live --provider openai --sku SKU-005 --warehouse WH-CHI --db data/openai-demo.sqlite3
uv run --no-sync python -m supply_chain_agent.llm.live --provider anthropic --sku SKU-005 --warehouse WH-CHI --db data/anthropic-demo.sqlite3
```

Optional input/output USD per million token rates can be supplied from official pricing. Without both configured, cost is null. Estimates use reported uncached-equivalent token counts and do not account for discounts, cached tokens or other charges. Failed requests may still incur provider charges; accounting can be incomplete. No automatic retries are performed. Five rounds maximum, eight calls per round, 700 output tokens per request, 30-second HTTPX timeout. These limits are not a hard dollar budget or end-to-end deadline. Rate limits and malformed responses trigger a labeled deterministic fallback; missing credentials cause a configuration error before execution. If a proposal already exists after a provider failure, it is retained, not recreated. All executions target the explicit planning scope, including fallback.

JSONL reports at reports/live/traces.jsonl contain provider, model, prompt hash, request attempts, reported token counts, duration, tool timing/status, and typed decision. Raw prompts, keys and model commentary are not logged. Reports contain synthetic business data. Live requests are not benchmark accuracy measurements. MockTransport tests verify message structure and control flow without contacting providers.

References:
- https://platform.openai.com/docs/guides/function-calling
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls

Limitations: no cross-provider failover, live evaluation suite, verified free-text factuality, or API endpoint for live mode yet. No live requests were executed during patch development. The existing planner's limitations still apply.
