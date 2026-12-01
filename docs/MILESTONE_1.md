# Milestone 1 — Deterministic Offline Core

## Goal
Prove the project can make explainable replenishment calculations without relying on an LLM.

## Mathematical choices

- Average daily demand: arithmetic mean of the latest 30 daily observations.
- Forecast: average daily demand × requested horizon.
- Safety stock: `avg_daily_demand × sqrt(lead_time_days) × 0.5 × (1 + 1 - reliability)`.
- Reorder point: `avg_daily_demand × lead_time_days + safety_stock`.
- Days remaining: `(on_hand + incoming) / avg_daily_demand`.
- Supplier score: 45% reliability + 35% normalized cost score + 20% normalized lead-time score.
- Replenishment target: reorder point + 7 days of average demand.
- Order quantity: rounded up to MOQ, then capped by remaining per-SKU storage capacity.

These formulas are intentionally simple and transparent for the MVP. They are baselines, not claims of optimal production planning.
