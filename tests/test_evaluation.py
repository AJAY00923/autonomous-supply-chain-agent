import json
from pathlib import Path
from supply_chain_agent.evaluation.runner import run, evaluate_case


def test_versioned_suite(tmp_path):
    summary = run(Path('data/generated'), Path('evaluations/scenarios.json'), tmp_path)
    assert summary['cases'] == 30
    assert summary['passed'] == 30
    assert summary['orders_checked'] > 0
    assert summary['order_constraint_violation_rate'] == 0
    assert summary['live_llm_requests'] == 0
    assert summary['inference_cost'] is None
    rows = [json.loads(line) for line in (tmp_path/'traces.jsonl').read_text().splitlines()]
    assert len({r['run_id'] for r in rows}) == 30
    assert sum(r['schema_valid'] for r in rows) == 28
    assert {r['error'] for r in rows if r['error']} == {'ValidationError','RuntimeError'}
    assert (tmp_path/'results.csv').exists()


def test_wrong_expectation_detected(tmp_path):
    row = evaluate_case({'id':'negative-control','sku':'SKU-001','warehouse':'WH-CHI','expected':'proposed'}, Path('data/generated'), tmp_path/'case.sqlite3')
    assert not row['correct']
    assert row['actual'] == 'no_order'
