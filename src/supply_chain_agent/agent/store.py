import sqlite3
from contextlib import contextmanager
from pathlib import Path
from supply_chain_agent.domain.orders import Order

class OrderStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')

    @contextmanager
    def transaction(self):
        conn = sqlite3.connect(self.path, timeout=10)
        try:
            conn.execute('BEGIN IMMEDIATE')
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def read(conn):
        return [Order.model_validate_json(row[0]) for row in conn.execute('SELECT payload FROM orders ORDER BY rowid')]

    def list(self):
        with self.transaction() as conn:
            return self.read(conn)

    def decide(self, order_id: str, approve: bool):
        with self.transaction() as conn:
            row = conn.execute('SELECT payload FROM orders WHERE id=?', (order_id,)).fetchone()
            if row is None:
                raise ValueError('Unknown order')
            order = Order.model_validate_json(row[0])
            if order.approval_status != 'pending':
                raise ValueError('Only pending orders can be decided')
            order.approval_status = 'approved' if approve else 'rejected'
            conn.execute('UPDATE orders SET payload=? WHERE id=?', (order.model_dump_json(), order_id))
            return order
