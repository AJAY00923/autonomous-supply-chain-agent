from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from supply_chain_agent.api.main import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Path('data/generated'), tmp_path / 'orders.sqlite3')) as client:
        yield client


def test_health(client):
    assert client.get('/health').json() == {'status': 'ok', 'provider': 'offline_mock', 'simulated': True}


def test_inventory(client):
    rows = client.get('/inventory', params={'sku': 'SKU-001', 'warehouse': 'WH-CHI'}).json()
    assert len(rows) == 1 and rows[0]['sku'] == 'SKU-001'
    assert len(client.get('/inventory').json()) == 300


def test_suppliers(client):
    rows = client.get('/suppliers', params={'sku': 'SKU-001'}).json()
    assert rows and all(row['sku'] == 'SKU-001' for row in rows)


def test_no_order(client):
    response = client.post('/plan', json={'sku': 'SKU-001', 'warehouse': 'WH-CHI'})
    assert response.status_code == 200 and response.json()['action'] == 'no_order'


def test_invalid_request(client):
    assert client.post('/plan', json={'sku': 'SKU-001'}).status_code == 422
    assert client.post('/plan', json={'sku': 'BAD', 'warehouse': 'WH-CHI'}).json()['action'] == 'blocked'


def test_order_lifecycle(client):
    request = {'sku': 'SKU-005', 'warehouse': 'WH-CHI'}
    result = client.post('/plan', json=request).json()
    assert result['action'] == 'proposed'
    order_id = result['order']['order_id']
    duplicate = client.post('/plan', json=request).json()
    assert duplicate['action'] == 'duplicate' and duplicate['order']['order_id'] == order_id
    assert len(client.get('/orders').json()) == 1
    assert client.post(f'/orders/{order_id}/approve').json()['approval_status'] == 'approved'
    assert client.post(f'/orders/{order_id}/reject').status_code == 409
    assert client.get('/metrics').json()['approved'] == 1


def test_rejection(client):
    request = {'sku': 'SKU-005', 'warehouse': 'WH-CHI'}
    order = client.post('/plan', json=request).json()['order']
    assert client.post(f"/orders/{order['order_id']}/reject").json()['approval_status'] == 'rejected'
    assert client.get('/metrics').json()['active_estimated_cost'] == 0
    assert client.post('/plan', json=request).json()['order']['order_id'] != order['order_id']


def test_unknown_order(client):
    assert client.post('/orders/missing/approve').status_code == 404


def test_openapi(client):
    assert '/plan' in client.get('/openapi.json').json()['paths']
    assert client.get('/docs').status_code == 200
