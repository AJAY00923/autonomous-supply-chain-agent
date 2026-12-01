from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class InventoryRecord(BaseModel):
    sku: str
    warehouse_id: str
    on_hand: int = Field(ge=0)
    incoming: int = Field(ge=0)
    capacity: int = Field(gt=0)


class SupplierOffer(BaseModel):
    supplier_id: str
    sku: str
    unit_cost: float = Field(gt=0)
    lead_time_days: int = Field(gt=0)
    reliability: float = Field(ge=0, le=1)
    min_order_qty: int = Field(gt=0)


class ReplenishmentDecision(BaseModel):
    sku: str
    warehouse_id: str
    average_daily_demand: float = Field(ge=0)
    safety_stock: float = Field(ge=0)
    reorder_point: float = Field(ge=0)
    inventory_position: int
    days_remaining: float | None
    stockout_risk: Literal["low", "medium", "high"]
    supplier_id: str | None = None
    recommended_quantity: int = Field(ge=0)
    estimated_cost: float = Field(ge=0)
    expected_arrival: date | None = None
    action: Literal["no_order", "replenish"]
    justification: str
