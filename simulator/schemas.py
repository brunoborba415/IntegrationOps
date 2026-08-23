'''Contratos Pydantic dos recursos e controles do simulador.'''

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from simulator.state import IntegrationName, SimulationMode


class OrderResponse(BaseModel):
    '''Pedido fictício retornado pela Order API.'''

    order_id: str
    status: str
    customer_reference: str
    item_count: int


class InventoryResponse(BaseModel):
    '''Posição fictícia de estoque retornada pela Inventory API.'''

    sku: str
    available_quantity: int
    reserved_quantity: int
    warehouse: str


class BillingResponse(BaseModel):
    '''Fatura fictícia retornada pela Billing API.'''

    invoice_id: str
    status: str
    amount: Decimal
    currency: str


class SimulationUpdate(BaseModel):
    '''Comportamento solicitado e atraso artificial opcional.'''

    mode: SimulationMode
    delay_ms: int | None = Field(default=None, ge=0, le=120_000)


class SimulationStateResponse(BaseModel):
    '''Representação pública do estado ativo da simulação.'''

    integration: IntegrationName
    mode: SimulationMode
    delay_ms: int
    updated_at: datetime
