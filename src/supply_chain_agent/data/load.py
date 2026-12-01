from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class SupplyChainData:
    products: pd.DataFrame
    warehouses: pd.DataFrame
    suppliers: pd.DataFrame
    inventory: pd.DataFrame
    demand: pd.DataFrame


def load_dataset(data_dir: Path) -> SupplyChainData:
    required = {
        "products": "products.csv",
        "warehouses": "warehouses.csv",
        "suppliers": "supplier_offers.csv",
        "inventory": "inventory.csv",
        "demand": "demand_history.csv",
    }
    missing = [filename for filename in required.values() if not (data_dir / filename).exists()]
    if missing:
        raise FileNotFoundError(f"Missing generated files: {', '.join(missing)}")

    return SupplyChainData(
        products=pd.read_csv(data_dir / required["products"]),
        warehouses=pd.read_csv(data_dir / required["warehouses"]),
        suppliers=pd.read_csv(data_dir / required["suppliers"]),
        inventory=pd.read_csv(data_dir / required["inventory"]),
        demand=pd.read_csv(data_dir / required["demand"]),
    )
