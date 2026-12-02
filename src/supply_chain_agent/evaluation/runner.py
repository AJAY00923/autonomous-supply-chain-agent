"""Offline regression suite; expected outcomes are authored in scenarios.json."""
import argparse
import csv
import hashlib
import json
import logging
import tempfile
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore
from supply_chain_agent.domain.orders import Plan

log = logging.getLogger(__name__)


def evaluate_case(case: dict, data_dir: Path, db: Path) -> dict:
    planner = Planner(data_dir, OrderStore(db))
    d = planner.data
    sku, wh = case['sku'], case['warehouse']
    im = (d.inventory.sku == sku) & (d.inventory.warehouse_id == wh)
    dm = (d.demand.sku == sku) & (d.demand.warehouse_id == wh)
    sm = d.suppliers.sku == sku
    wm = d.warehouses.warehouse_id == wh
    for key in ('on_hand', 'incoming'):
        if key in case:
            d.inventory.loc[im, key] = case[key]
    for key, frame, mask, col in [('demand', d.demand, dm, 'units_demanded'), ('lead', d.suppliers, sm, 'lead_time_days'), ('budget', d.warehouses, wm, 'operational_budget'), ('capacity', d.warehouses, wm, 'capacity_units')]:
        if key in case:
            frame.loc[mask, col] = case[key]
    if case.get('missing_supplier'):
        d.suppliers.drop(d.suppliers.index[sm], inplace=True)
    if case.get('missing_demand'):
        d.demand.drop(d.demand.index[dm], inplace=True)
    if case.get('donor'):
        donor = (d.inventory.sku == sku) & (d.inventory.warehouse_id == 'WH-DAL')
        d.inventory.loc[donor, 'on_hand'] = 400
        d.inventory.loc[donor, 'incoming'] = 0
        d.demand.loc[(d.demand.sku == sku) & (d.demand.warehouse_id == 'WH-DAL'), 'units_demanded'] = 1
    req = (case.get('request_sku', sku), case.get('request_warehouse', wh))
    prior = planner.plan(*req) if case.get('repeat') else None
    start = perf_counter()
    result = None
    error = None
    violations = []
    schema_valid = False
    try:
        if case.get('fault') == 'tool':
            with patch('supply_chain_agent.agent.planner.inventory_lookup', side_effect=RuntimeError('injected tool failure')):
                raw = planner.plan(*req)
        elif case.get('fault') == 'schema':
            raw = {'action': 'invented'}
        else:
            raw = planner.plan(*req)
        result = Plan.model_validate(raw.model_dump() if isinstance(raw, Plan) else raw)
        schema_valid = True
        if result.order:
            o = result.order
            inv = d.inventory[im].iloc[0]
            warehouse = d.warehouses[wm].iloc[0]
            if o.sku != sku or o.warehouse_id != wh or o.quantity <= 0:
                violations.append('identity_or_quantity')
            if o.quantity + inv.on_hand + inv.incoming > inv.capacity:
                violations.append('sku_capacity')
            active = [x for x in planner.store.list() if x.approval_status != 'rejected' and x.warehouse_id == wh]
            if sum(x.estimated_cost for x in active) > warehouse.operational_budget + 1e-6:
                violations.append('budget')
            if sum(x.quantity for x in active) + d.inventory.loc[d.inventory.warehouse_id == wh, ['on_hand','incoming']].sum().sum() > warehouse.capacity_units:
                violations.append('warehouse_capacity')
            if o.kind == 'purchase':
                offers = d.suppliers[(d.suppliers.sku == sku) & (d.suppliers.supplier_id == o.source)]
                if offers.empty:
                    violations.append('unknown_supplier')
                else:
                    offer = offers.iloc[0]
                    if o.quantity % offer.min_order_qty or abs(o.estimated_cost - round(o.quantity * offer.unit_cost, 2)) > .001:
                        violations.append('moq_or_cost')
            else:
                donor = d.inventory[(d.inventory.sku == sku) & (d.inventory.warehouse_id == o.source)]
                if donor.empty or o.source == wh or o.quantity > donor.iloc[0].on_hand:
                    violations.append('transfer_stock')
            if o.approval_status != 'pending':
                violations.append('approval')
    except Exception as exc:
        error = type(exc).__name__
    elapsed = (perf_counter() - start) * 1000
    action = result.action if result else 'error'
    correct = action == case['expected'] and (not case.get('kind') or bool(result and result.order and result.order.kind == case['kind']))
    if case.get('repeat'):
        correct = correct and bool(result and result.order and prior and prior.order and result.order.order_id == prior.order.order_id and len(planner.store.list()) == 1)
    if error and action != 'error':
        correct = False
    if action == 'error':
        correct = correct and error == {'schema':'ValidationError','tool':'RuntimeError'}.get(case.get('fault'))
    row = dict(run_id=str(uuid4()), case_id=case['id'], provider='offline_mock', expected=case['expected'], actual=action, correct=bool(correct), schema_valid=schema_valid, violations=violations, proposed_order=bool(result and result.order), sku=req[0], warehouse=req[1], order=result.order.model_dump(mode='json') if result and result.order else None, tools=result.tools if result else [], error=error, duration_ms=round(elapsed,3), input_tokens=None, output_tokens=None, inference_cost=None)
    log.info(json.dumps(row))
    return row


def run(data_dir: Path, scenarios: Path, output: Path) -> dict:
    source = scenarios.read_bytes()
    suite = json.loads(source)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        rows = [evaluate_case(c, data_dir, Path(tmp)/f'{i}.sqlite3') for i,c in enumerate(suite['cases'])]
    n = len(rows)
    orders = [r for r in rows if r['proposed_order']]
    summary = dict(mode='offline_mock', version=suite['version'], scenario_sha256=hashlib.sha256(source).hexdigest(), cases=n, passed=sum(r['correct'] and not r['violations'] for r in rows), decision_accuracy=sum(r['correct'] for r in rows)/n, schema_validity=sum(r['schema_valid'] for r in rows)/n, orders_checked=len(orders), order_constraint_violation_rate=sum(bool(r['violations']) for r in orders)/len(orders) if orders else None, mean_duration_ms=sum(r['duration_ms'] for r in rows)/n, live_llm_requests=0, token_usage=None, inference_cost=None)
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (output/'traces.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    with (output/'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', type=Path, default=Path('data/generated'))
    p.add_argument('--scenarios', type=Path, default=Path('evaluations/scenarios.json'))
    p.add_argument('--output', type=Path, default=Path('reports/offline'))
    args = p.parse_args()
    summary = run(args.data, args.scenarios, args.output)
    print(json.dumps(summary, indent=2))
    raise SystemExit(int(summary['passed'] != summary['cases']))

if __name__ == '__main__':
    main()
