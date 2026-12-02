"""Credential-free HTTP smoke test against a fresh demo database."""
import json
import os
from urllib.request import Request, urlopen

BASE = os.environ.get('SMOKE_API_URL', 'http://127.0.0.1:8000').rstrip('/')


def request(path, payload=None, method='GET'):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(BASE + path, data=data, method=method,
                  headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=10) as response:
        return json.load(response)


def main():
    assert request('/health')['status'] == 'ok'
    assert request('/orders') == [], 'Use a fresh demo database for this test'
    healthy = request('/plan', {'sku': 'SKU-001', 'warehouse': 'WH-CHI'}, 'POST')
    assert healthy['action'] == 'no_order'
    payload = {'sku': 'SKU-005', 'warehouse': 'WH-CHI'}
    proposal = request('/plan', payload, 'POST')
    assert proposal['action'] == 'proposed'
    order = proposal['order']
    assert order['validation_status'] == 'valid' and order['approval_status'] == 'pending'
    duplicate = request('/plan', payload, 'POST')
    assert duplicate['action'] == 'duplicate' and duplicate['order']['order_id'] == order['order_id']
    approved = request('/orders/' + order['order_id'] + '/approve', method='POST')
    assert approved['approval_status'] == 'approved'
    metrics = request('/metrics')
    assert metrics['total_orders'] == metrics['approved'] == 1
    print(json.dumps({'status': 'passed', 'provider': 'offline_mock', 'metrics': metrics}, indent=2))


if __name__ == '__main__':
    main()
