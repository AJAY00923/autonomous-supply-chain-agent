import pandas as pd

from supply_chain_agent.tools.inventory import (
    days_of_inventory_remaining,
    reorder_point,
    safety_stock,
    stockout_risk,
)
from supply_chain_agent.tools.procurement import purchase_order_cost, purchase_quantity, select_supplier


def test_inventory_math() -> None:
    ss = safety_stock(avg_daily_demand=10, lead_time_days=4, reliability=0.9)
    assert ss > 0
    assert reorder_point(10, 4, ss) == 40 + ss
    assert days_of_inventory_remaining(50, 10, 10) == 6
    assert stockout_risk(3, 5) == "high"


def test_purchase_quantity_respects_moq() -> None:
    qty = purchase_quantity(
        inventory_position=20,
        reorder_point_units=50,
        avg_daily_demand=10,
        review_period_days=7,
        min_order_qty=25,
        capacity_remaining=500,
    )
    assert qty > 0
    assert qty % 25 == 0


def test_purchase_quantity_no_order_when_above_reorder_point() -> None:
    assert purchase_quantity(100, 50, 10, 7, 25, 500) == 0


def test_supplier_selection_is_deterministic() -> None:
    suppliers = pd.DataFrame(
        [
            {"supplier_id": "A", "sku": "SKU-001", "unit_cost": 10.0, "lead_time_days": 7, "reliability": 0.99, "min_order_qty": 25},
            {"supplier_id": "B", "sku": "SKU-001", "unit_cost": 9.0, "lead_time_days": 5, "reliability": 0.90, "min_order_qty": 25},
        ]
    )
    selected = select_supplier(suppliers, "SKU-001")
    assert selected["supplier_id"] in {"A", "B"}
    assert select_supplier(suppliers, "SKU-001")["supplier_id"] == selected["supplier_id"]


def test_purchase_order_cost() -> None:
    assert purchase_order_cost(25, 3.5) == 87.5


def test_purchase_quantity_capacity_cap_preserves_moq() -> None:
    qty = purchase_quantity(
        inventory_position=10,
        reorder_point_units=100,
        avg_daily_demand=20,
        review_period_days=7,
        min_order_qty=50,
        capacity_remaining=133,
    )
    assert qty == 100
    assert qty % 50 == 0
