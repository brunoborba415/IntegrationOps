'''Order API simulator routes.'''

from typing import Annotated

from fastapi import APIRouter, Path, Response

from simulator.behavior import apply_simulated_behavior
from simulator.schemas import OrderResponse
from simulator.state import IntegrationName


router = APIRouter(prefix='/orders', tags=['Order API'])


@router.get(
    '/{order_id}',
    response_model=OrderResponse,
    summary='Get a fictitious order',
)
async def get_order(
    order_id: Annotated[
        str,
        Path(min_length=1, max_length=50, pattern=r'^[A-Za-z0-9-]+$'),
    ],
) -> OrderResponse | Response:
    '''Return deterministic demonstration data or the configured behavior.'''
    simulated_response = await apply_simulated_behavior(IntegrationName.ORDER)
    if simulated_response is not None:
        return simulated_response

    return OrderResponse(
        order_id=order_id,
        status='PROCESSING',
        customer_reference=f'CUST-DEMO-{order_id[-4:].upper()}',
        item_count=(sum(map(ord, order_id)) % 5) + 1,
    )

