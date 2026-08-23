'''Pydantic contracts for simulator resources and controls.'''

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from simulator.state import IntegrationName, SimulationMode


class OrderResponse(BaseModel):
    '''Fictitious order returned by Order API.'''

    order_id: str
    status: str
    customer_reference: str
    item_count: int


class InventoryResponse(BaseModel):
    '''Fictitious stock position returned by Inventory API.'''

    sku: str
    available_quantity: int
    reserved_quantity: int
    warehouse: str


class BillingResponse(BaseModel):
    '''Fictitious invoice returned by Billing API.'''

    invoice_id: str
    status: str
    amount: Decimal
    currency: str


class SimulationUpdate(BaseModel):
    '''Requested behavior and optional artificial response delay.'''

    mode: SimulationMode
    delay_ms: int | None = Field(default=None, ge=0, le=120_000)


class SimulationStateResponse(BaseModel):
    '''Public representation of the active simulation state.'''

    integration: IntegrationName
    mode: SimulationMode
    delay_ms: int
    updated_at: datetime

