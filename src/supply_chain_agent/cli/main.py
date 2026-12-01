from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

from supply_chain_agent.data.generate import generate_dataset
from supply_chain_agent.data.load import load_dataset
from supply_chain_agent.domain.models import ReplenishmentDecision
from supply_chain_agent.tools.inventory import (
    average_daily_demand,
    days_of_inventory_remaining,
    inventory_lookup,
    reorder_point,
    safety_stock,
    stockout_risk,
)
from supply_chain_agent.tools.procurement import purchase_order_cost, purchase_quantity, select_supplier


def plan_replenishment(data_dir: Path, sku: str, warehouse_id: str) -> ReplenishmentDecision:
    data = load_dataset(data_dir)
    inv = inventory_lookup(data.inventory, sku, warehouse_id)
    supplier = select_supplier(data.suppliers, sku)

    avg = average_daily_demand(data.demand, sku, warehouse_id)
    ss = safety_stock(avg, int(supplier["lead_time_days"]), float(supplier["reliability"]))
    rop = reorder_point(avg, int(supplier["lead_time_days"]), ss)
    inventory_position = int(inv["on_hand"] + inv["incoming"])
    days_remaining = days_of_inventory_remaining(int(inv["on_hand"]), int(inv["incoming"]), avg)
    risk = stockout_risk(days_remaining, int(supplier["lead_time_days"]))
    capacity_remaining = max(0, int(inv["capacity"] - inventory_position))
    qty = purchase_quantity(
        inventory_position=inventory_position,
        reorder_point_units=rop,
        avg_daily_demand=avg,
        review_period_days=7,
        min_order_qty=int(supplier["min_order_qty"]),
        capacity_remaining=capacity_remaining,
    )
    cost = purchase_order_cost(qty, float(supplier["unit_cost"]))

    if qty > 0:
        justification = (
            f"Inventory position {inventory_position} is below reorder point {rop:.1f}; "
            f"selected {supplier['supplier_id']} using reliability/cost/lead-time ranking."
        )
        action = "replenish"
        arrival = date.today() + timedelta(days=int(supplier["lead_time_days"]))
        supplier_id = str(supplier["supplier_id"])
    else:
        justification = f"Inventory position {inventory_position} is at or above reorder point {rop:.1f}."
        action = "no_order"
        arrival = None
        supplier_id = None

    return ReplenishmentDecision(
        sku=sku,
        warehouse_id=warehouse_id,
        average_daily_demand=round(avg, 2),
        safety_stock=round(ss, 2),
        reorder_point=round(rop, 2),
        inventory_position=inventory_position,
        days_remaining=None if days_remaining is None else round(days_remaining, 2),
        stockout_risk=risk,
        supplier_id=supplier_id,
        recommended_quantity=qty,
        estimated_cost=cost,
        expected_arrival=arrival,
        action=action,
        justification=justification,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Autonomous Supply Chain Agent - Milestone 1 CLI")
    parser.add_argument("--data-dir", default="data/generated")
    parser.add_argument("--sku", default="SKU-001")
    parser.add_argument("--warehouse", default="WH-CHI")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--regenerate", action="store_true")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if args.regenerate or not (data_dir / "inventory.csv").exists():
        generate_dataset(data_dir, seed=args.seed)

    decision = plan_replenishment(data_dir, args.sku, args.warehouse)
    print("OFFLINE DETERMINISTIC DEMO — no LLM used")
    print(decision.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
