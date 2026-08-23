'''Rotas do simulador da Billing API.'''

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Path, Response

from simulator.behavior import apply_simulated_behavior
from simulator.schemas import BillingResponse
from simulator.state import IntegrationName


router = APIRouter(prefix='/billing', tags=['Billing API'])


@router.get(
    '/invoices/{invoice_id}',
    response_model=BillingResponse,
    summary='Consultar uma fatura fictícia',
)
async def get_invoice(
    invoice_id: Annotated[
        str,
        Path(min_length=1, max_length=50, pattern=r'^[A-Za-z0-9-]+$'),
    ],
) -> BillingResponse | Response:
    '''Retorna dados determinísticos de faturamento ou o modo configurado.'''
    simulated_response = await apply_simulated_behavior(IntegrationName.BILLING)
    if simulated_response is not None:
        return simulated_response

    cents = (sum(map(ord, invoice_id)) % 50_000) + 1_000
    return BillingResponse(
        invoice_id=invoice_id,
        status='PENDING',
        amount=Decimal(cents) / Decimal(100),
        currency='USD',
    )
