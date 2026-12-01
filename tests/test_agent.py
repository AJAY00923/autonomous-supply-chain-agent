from pathlib import Path
import pytest
from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore

@pytest.fixture
def planner(tmp_path):
    return Planner(Path('data/generated'), OrderStore(tmp_path/'orders.db'))

def test_healthy(planner):
    assert planner.plan('SKU-001','WH-CHI').action == 'no_order'

def test_unknown(planner):
    assert planner.plan('BAD','WH-CHI').action == 'blocked'

def test_propose_duplicate_and_approve(planner):
    p = planner.plan('SKU-005','WH-CHI')
    assert p.action == 'proposed', p
    assert p.provider == 'offline_mock'
    assert p.order.quantity > 0
    assert p.order.approval_status == 'pending'
    assert planner.plan('SKU-005','WH-CHI').order.order_id == p.order.order_id
    assert planner.store.decide(p.order.order_id, True).approval_status == 'approved'
    with pytest.raises(ValueError):
        planner.store.decide(p.order.order_id, False)

def test_budget(planner):
    planner.data.warehouses.loc[:, 'operational_budget'] = 0
    assert planner.plan('SKU-005','WH-CHI').action == 'blocked'

def test_rejection_releases_reservation(planner):
    p = planner.plan('SKU-005','WH-CHI')
    planner.store.decide(p.order.order_id, False)
    assert planner.plan('SKU-005','WH-CHI').order.order_id != p.order.order_id

def test_capacity(planner):
    planner.data.warehouses.loc[:, 'capacity_units'] = 1
    assert planner.plan('SKU-005','WH-CHI').action == 'blocked'

def test_transfer(planner):
    d = planner.data
    mask = (d.inventory.sku == 'SKU-005') & (d.inventory.warehouse_id == 'WH-DAL')
    d.inventory.loc[mask, 'on_hand'] = 400
    d.inventory.loc[mask, 'incoming'] = 0
    demand_mask = (d.demand.sku == 'SKU-005') & (d.demand.warehouse_id == 'WH-DAL')
    d.demand.loc[demand_mask, 'units_demanded'] = 1
    p = planner.plan('SKU-005','WH-CHI')
    assert p.order.kind == 'transfer'
    assert p.order.source == 'WH-DAL'
    assert p.order.quantity <= 400
