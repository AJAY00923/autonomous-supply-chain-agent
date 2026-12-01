from datetime import date
from typing import Literal
from pydantic import BaseModel, Field

class Order(BaseModel):
    order_id: str
    sku: str
    warehouse_id: str
    kind: Literal['purchase', 'transfer']
    source: str
    quantity: int = Field(gt=0)
    estimated_cost: float = Field(ge=0, allow_inf_nan=False)
    expected_arrival: date
    justification: str
    validation_status: Literal['valid'] = 'valid'
    approval_status: Literal['pending', 'approved', 'rejected'] = 'pending'

class Plan(BaseModel):
    provider: Literal['offline_mock'] = 'offline_mock'
    action: Literal['no_order', 'blocked', 'proposed', 'duplicate']
    explanation: str
    tools: list[str]
    order: Order | None = None
