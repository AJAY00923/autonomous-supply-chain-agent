from __future__ import annotations

import math

import pandas as pd


def select_supplier(suppliers: pd.DataFrame, sku: str) -> pd.Series:
    """Rank eligible suppliers by a transparent deterministic score."""
    offers = suppliers[suppliers["sku"] == sku].copy()
    if offers.empty:
        raise ValueError(f"No supplier offers found for {sku}")

    cost_min, cost_max = offers["unit_cost"].min(), offers["unit_cost"].max()
    lead_min, lead_max = offers["lead_time_days"].min(), offers["lead_time_days"].max()

    def inverse_norm(value: float, lo: float, hi: float) -> float:
        return 1.0 if hi == lo else 1.0 - ((value - lo) / (hi - lo))

    offers["score"] = (
        0.45 * offers["reliability"]
        + 0.35 * offers["unit_cost"].map(lambda x: inverse_norm(float(x), float(cost_min), float(cost_max)))
        + 0.20 * offers["lead_time_days"].map(lambda x: inverse_norm(float(x), float(lead_min), float(lead_max)))
    )
    return offers.sort_values(["score", "reliability"], ascending=[False, False]).iloc[0]


def purchase_quantity(
    inventory_position: int,
    reorder_point_units: float,
    avg_daily_demand: float,
    review_period_days: int,
    min_order_qty: int,
    capacity_remaining: int,
) -> int:
    if inventory_position < 0 or avg_daily_demand < 0 or review_period_days <= 0 or min_order_qty <= 0:
        raise ValueError("Invalid purchase-quantity inputs")
    if capacity_remaining < 0:
        raise ValueError("capacity_remaining cannot be negative")
    if inventory_position >= reorder_point_units:
        return 0

    target_level = reorder_point_units + (avg_daily_demand * review_period_days)
    raw_qty = max(0, math.ceil(target_level - inventory_position))
    if raw_qty == 0:
        return 0
    rounded_qty = max(min_order_qty, math.ceil(raw_qty / min_order_qty) * min_order_qty)
    max_moq_fit = (capacity_remaining // min_order_qty) * min_order_qty
    if max_moq_fit < min_order_qty:
        return 0
    return min(rounded_qty, max_moq_fit)


def purchase_order_cost(quantity: int, unit_cost: float) -> float:
    if quantity < 0 or unit_cost < 0:
        raise ValueError("Quantity and cost cannot be negative")
    return round(quantity * unit_cost, 2)
