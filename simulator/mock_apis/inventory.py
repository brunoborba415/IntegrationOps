'''Rotas do simulador da Inventory API.'''

from typing import Annotated

from fastapi import APIRouter, Path, Response

from simulator.behavior import apply_simulated_behavior
from simulator.schemas import InventoryResponse
from simulator.state import IntegrationName


router = APIRouter(prefix='/inventory', tags=['Inventory API'])


@router.get(
    '/{sku}',
    response_model=InventoryResponse,
    summary='Consultar disponibilidade fictícia de estoque',
)
async def get_inventory(
    sku: Annotated[
        str,
        Path(min_length=1, max_length=50, pattern=r'^[A-Za-z0-9-]+$'),
    ],
) -> InventoryResponse | Response:
    '''Retorna dados determinísticos de estoque ou o comportamento configurado.'''
    simulated_response = await apply_simulated_behavior(
        IntegrationName.INVENTORY,
    )
    if simulated_response is not None:
        return simulated_response

    fingerprint = sum(map(ord, sku))
    return InventoryResponse(
        sku=sku,
        available_quantity=(fingerprint % 250) + 1,
        reserved_quantity=fingerprint % 20,
        warehouse='DEMO-WH-01',
    )
