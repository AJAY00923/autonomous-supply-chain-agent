"""Local REST interface; all order operations are simulated."""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore
from supply_chain_agent.domain.models import InventoryRecord, SupplierOffer
from supply_chain_agent.domain.orders import Order, Plan


class PlanRequest(BaseModel):
    sku: str = Field(min_length=1, max_length=100)
    warehouse: str = Field(min_length=1, max_length=100)


class Health(BaseModel):
    status: Literal['ok'] = 'ok'
    provider: Literal['offline_mock'] = 'offline_mock'
    simulated: bool = True


class Metrics(BaseModel):
    provider: Literal['offline_mock'] = 'offline_mock'
    total_orders: int
    pending: int
    approved: int
    rejected: int
    active_estimated_cost: float


def create_app(data_dir: Path = Path('data/generated'),
               db_path: Path = Path('data/orders.sqlite3')) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.planner = Planner(data_dir, OrderStore(db_path))
        yield

    app = FastAPI(title='Autonomous Supply Chain Agent', version='0.1.0',
                  description='Offline mock planning; no real purchases. Local demo only.',
                  lifespan=lifespan)

    def planner() -> Planner:
        return app.state.planner

    @app.get('/health', response_model=Health)
    def health():
        planner().store.list()  # verify DB access, not merely process availability
        return Health()

    @app.get('/inventory', response_model=list[InventoryRecord])
    def inventory(sku: str | None = None, warehouse: str | None = None):
        rows = planner().data.inventory
        if sku is not None:
            rows = rows[rows.sku == sku]
        if warehouse is not None:
            rows = rows[rows.warehouse_id == warehouse]
        return [InventoryRecord.model_validate(row) for row in rows.to_dict('records')]

    @app.get('/suppliers', response_model=list[SupplierOffer])
    def suppliers(sku: str | None = None):
        rows = planner().data.suppliers
        if sku is not None:
            rows = rows[rows.sku == sku]
        return [SupplierOffer.model_validate(row) for row in rows.to_dict('records')]

    @app.post('/plan', response_model=Plan)
    def plan(request: PlanRequest):
        return planner().plan(request.sku, request.warehouse)

    @app.get('/orders', response_model=list[Order])
    def orders():
        return planner().store.list()

    def decide(order_id: str, approve: bool) -> Order:
        try:
            return planner().store.decide(order_id, approve)
        except ValueError as exc:
            raise HTTPException(status_code=404 if str(exc) == 'Unknown order' else 409,
                                detail=str(exc)) from exc

    @app.post('/orders/{order_id}/approve', response_model=Order)
    def approve(order_id: str):
        return decide(order_id, True)

    @app.post('/orders/{order_id}/reject', response_model=Order)
    def reject(order_id: str):
        return decide(order_id, False)

    @app.get('/metrics', response_model=Metrics)
    def metrics():
        orders = planner().store.list()
        return Metrics(total_orders=len(orders),
                       pending=sum(o.approval_status == 'pending' for o in orders),
                       approved=sum(o.approval_status == 'approved' for o in orders),
                       rejected=sum(o.approval_status == 'rejected' for o in orders),
                       active_estimated_cost=round(sum(o.estimated_cost for o in orders
                                                       if o.approval_status != 'rejected'), 2))
    return app


app = create_app(Path(os.getenv('SUPPLY_CHAIN_DATA_DIR', 'data/generated')),
                 Path(os.getenv('SUPPLY_CHAIN_DB', 'data/orders.sqlite3')))
