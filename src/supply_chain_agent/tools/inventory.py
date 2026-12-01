from __future__ import annotations

import math

import pandas as pd


def inventory_lookup(inventory: pd.DataFrame, sku: str, warehouse_id: str) -> pd.Series:
    match = inventory[(inventory["sku"] == sku) & (inventory["warehouse_id"] == warehouse_id)]
    if match.empty:
        raise ValueError(f"Unknown SKU/warehouse combination: {sku} at {warehouse_id}")
    return match.iloc[0]


def average_daily_demand(demand: pd.DataFrame, sku: str, warehouse_id: str, lookback_days: int = 30) -> float:
    if lookback_days <= 0:
        raise ValueError("lookback_days must be positive")
    rows = demand[(demand["sku"] == sku) & (demand["warehouse_id"] == warehouse_id)].copy()
    if rows.empty:
        raise ValueError(f"No demand history for {sku} at {warehouse_id}")
    rows["date"] = pd.to_datetime(rows["date"])
    rows = rows.sort_values("date").tail(lookback_days)
    return float(rows["units_demanded"].mean())


def demand_forecast(demand: pd.DataFrame, sku: str, warehouse_id: str, horizon_days: int = 7, lookback_days: int = 30) -> float:
    """Naive baseline: recent average daily demand multiplied by horizon."""
    if horizon_days <= 0:
        raise ValueError("horizon_days must be positive")
    return average_daily_demand(demand, sku, warehouse_id, lookback_days) * horizon_days


def safety_stock(avg_daily_demand: float, lead_time_days: int, reliability: float, service_factor: float = 0.5) -> float:
    """Simple deterministic buffer, larger for unreliable suppliers and longer lead times."""
    if avg_daily_demand < 0 or lead_time_days <= 0 or not 0 <= reliability <= 1:
        raise ValueError("Invalid safety-stock inputs")
    unreliability_multiplier = 1.0 + (1.0 - reliability)
    return avg_daily_demand * math.sqrt(lead_time_days) * service_factor * unreliability_multiplier


def reorder_point(avg_daily_demand: float, lead_time_days: int, safety_stock_units: float) -> float:
    return avg_daily_demand * lead_time_days + safety_stock_units


def days_of_inventory_remaining(on_hand: int, incoming: int, avg_daily_demand: float) -> float | None:
    if on_hand < 0 or incoming < 0 or avg_daily_demand < 0:
        raise ValueError("Inventory and demand cannot be negative")
    if avg_daily_demand == 0:
        return None
    return (on_hand + incoming) / avg_daily_demand


def stockout_risk(days_remaining: float | None, lead_time_days: int) -> str:
    if days_remaining is None:
        return "low"
    if days_remaining < lead_time_days:
        return "high"
    if days_remaining < lead_time_days * 1.5:
        return "medium"
    return "low"
