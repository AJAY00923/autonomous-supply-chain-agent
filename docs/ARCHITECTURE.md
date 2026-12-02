# Architecture and decision model

## Components and trust boundaries

```mermaid
sequenceDiagram
    participant U as Operator
    participant M as Optional model
    participant P as Python planner
    participant D as Synthetic CSV
    participant S as SQLite
    U->>M: Scoped SKU, warehouse and request
    M->>P: Inventory and supplier reads
    P->>D: Read snapshot
    P-->>M: Retrieved facts
    M->>P: Plan tool
    P->>S: Transaction, validate reservations and persist
    P-->>M: Typed decision
    M-->>U: Commentary and authoritative plan
    U->>S: Simulated approval through CLI or API
```

Offline CLI and REST calls bypass the model. The sequence is illustrative for live mode; actual tool order and requests depend on provider responses. The planner is the source of truth. A live model receives only the explicitly scoped planning tools, with no approval tool. Provider failures can trigger a labeled offline fallback. The application permits one plan result per live run.

## Deterministic mathematics

Let d be mean demand over the latest 30 observations, L supplier lead time in days, r reliability (0 to 1), and I = on-hand + incoming inventory.

- Forecast over h days: d × h.
- Heuristic safety stock: d × sqrt(L) × 0.5 × (2 − r). This is not a statistically calibrated service-level guarantee.
- Reorder point R = d × L + safety stock.
- Days remaining: I / d, or undefined when demand is zero. The snapshot does not model incoming arrival timing.
- Risk: high if days remaining is below L; medium if below 1.5 × L; otherwise low.
- Supplier score: 0.45 × reliability + 0.35 × inverse normalized unit cost + 0.20 × inverse normalized lead time. Equal-range normalization returns 1.
- Purchase target: ceil(R + 7 × d − I), rounded up to an MOQ multiple and capped by feasible MOQ multiples under budget and capacity. Re-ranked offers can have different reorder points.
- Purchase cost: quantity × unit cost, rounded to cents.
- Transfer heuristic: a donor retains its computed reorder buffer in on-hand stock, subtracting existing outbound reservations. Assumed cost $1/unit and two-day lead time; donor ordering is deterministic, not a network optimization.

## State and constraints

Pending and approved orders reserve capacity and budget; rejection releases reservations. The store serializes proposal creation with SQLite transactions, detects active SKU/warehouse duplicates and allows pending orders to become approved or rejected. Approved orders remain reserved until a future inventory lifecycle is implemented. No real inventory is moved. Use separate databases for separate snapshots.

## Evaluation and failure boundaries

The offline runner uses versioned scenarios and isolated SQLite databases. It compares actual actions with independent expected outcomes and validates returned orders against defined constraints. Two injected error cases demonstrate evaluator detection, not production recovery. Read the detailed denominator definitions in [MILESTONE_4.md](MILESTONE_4.md). Live provider protocol tests use HTTP mocks. No claim of live model accuracy, production reliability or realized cost savings is supported.

## Design alternatives

A direct HTTP adapter avoids framework overhead and exposes message protocol mechanics; a framework could later simplify graph state and retries. SQLite is sufficient for single-node local demonstrations; PostgreSQL and authenticated service boundaries would be preferable for concurrent production deployments. Deterministic heuristics keep arithmetic auditable but do not guarantee optimal replenishment or avoid stockouts. Model commentary must not be used as authorization.
