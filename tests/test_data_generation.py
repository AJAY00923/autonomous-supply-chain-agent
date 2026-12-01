from pathlib import Path

import pandas as pd

from supply_chain_agent.data.generate import generate_dataset


def test_data_generation_shapes_and_reproducibility(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    generate_dataset(first, seed=42)
    generate_dataset(second, seed=42)

    products_a = pd.read_csv(first / "products.csv")
    products_b = pd.read_csv(second / "products.csv")
    inventory = pd.read_csv(first / "inventory.csv")
    demand = pd.read_csv(first / "demand_history.csv")

    assert len(products_a) == 100
    assert len(inventory) == 300
    assert len(demand) == 90 * 100 * 3
    pd.testing.assert_frame_equal(products_a, products_b)
