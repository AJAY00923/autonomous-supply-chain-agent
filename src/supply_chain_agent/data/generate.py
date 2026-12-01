from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 42


def generate_dataset(output_dir: Path, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    """Generate a fully synthetic, reproducible supply-chain dataset."""
    rng = np.random.default_rng(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    skus = [f"SKU-{i:03d}" for i in range(1, 101)]
    warehouses = ["WH-CHI", "WH-DAL", "WH-ATL"]
    suppliers = [f"SUP-{i:02d}" for i in range(1, 6)]

    warehouse_df = pd.DataFrame(
        {
            "warehouse_id": warehouses,
            "capacity_units": [45_000, 40_000, 35_000],
            "operational_budget": [250_000.0, 220_000.0, 200_000.0],
        }
    )

    product_df = pd.DataFrame(
        {
            "sku": skus,
            "category": rng.choice(["beverage", "snack", "household", "personal_care"], size=100),
            "base_unit_cost": np.round(rng.uniform(3.0, 60.0, size=100), 2),
        }
    )

    supplier_rows: list[dict] = []
    for sku, base_cost in product_df[["sku", "base_unit_cost"]].itertuples(index=False):
        offered_by = rng.choice(suppliers, size=int(rng.integers(2, 5)), replace=False)
        for supplier in offered_by:
            supplier_rows.append(
                {
                    "supplier_id": supplier,
                    "sku": sku,
                    "unit_cost": round(float(base_cost * rng.uniform(0.92, 1.12)), 2),
                    "lead_time_days": int(rng.integers(2, 15)),
                    "reliability": round(float(rng.uniform(0.82, 0.995)), 3),
                    "min_order_qty": int(rng.choice([25, 50, 100, 200])),
                }
            )
    supplier_df = pd.DataFrame(supplier_rows)

    inventory_rows: list[dict] = []
    for warehouse in warehouses:
        per_sku_capacity = int(warehouse_df.loc[warehouse_df.warehouse_id.eq(warehouse), "capacity_units"].iloc[0] / 100)
        for sku in skus:
            inventory_rows.append(
                {
                    "warehouse_id": warehouse,
                    "sku": sku,
                    "on_hand": int(rng.integers(0, max(20, per_sku_capacity))),
                    "incoming": int(rng.choice([0, 0, 0, 25, 50, 100, 150])),
                    "capacity": per_sku_capacity,
                }
            )
    inventory_df = pd.DataFrame(inventory_rows)

    dates = pd.date_range(end=pd.Timestamp.today().normalize() - pd.Timedelta(days=1), periods=90, freq="D")
    demand_rows: list[dict] = []
    sku_base = {sku: float(rng.uniform(2.0, 25.0)) for sku in skus}
    wh_factor = {"WH-CHI": 1.10, "WH-DAL": 1.00, "WH-ATL": 0.90}
    for d in dates:
        dow_factor = 1.15 if d.dayofweek in (4, 5) else 1.0
        for warehouse in warehouses:
            for sku in skus:
                lam = max(0.2, sku_base[sku] * wh_factor[warehouse] * dow_factor)
                demand_rows.append(
                    {
                        "date": d.date().isoformat(),
                        "warehouse_id": warehouse,
                        "sku": sku,
                        "units_demanded": int(rng.poisson(lam)),
                    }
                )
    demand_df = pd.DataFrame(demand_rows)

    paths = {
        "products": output_dir / "products.csv",
        "warehouses": output_dir / "warehouses.csv",
        "suppliers": output_dir / "supplier_offers.csv",
        "inventory": output_dir / "inventory.csv",
        "demand": output_dir / "demand_history.csv",
    }
    product_df.to_csv(paths["products"], index=False)
    warehouse_df.to_csv(paths["warehouses"], index=False)
    supplier_df.to_csv(paths["suppliers"], index=False)
    inventory_df.to_csv(paths["inventory"], index=False)
    demand_df.to_csv(paths["demand"], index=False)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic supply-chain data")
    parser.add_argument("--output-dir", default="data/generated")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    paths = generate_dataset(Path(args.output_dir), args.seed)
    print("Synthetic dataset generated:")
    for name, path in paths.items():
        print(f"  {name}: {path}")


if __name__ == "__main__":
    main()
