'''Ponto de entrada FastAPI dos simuladores Order, Inventory e Billing.'''

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from simulator.mock_apis.billing import router as billing_router
from simulator.mock_apis.inventory import router as inventory_router
from simulator.mock_apis.order import router as order_router
from simulator.simulation import router as simulation_router
from simulator.state import simulation_registry


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    '''Inicia todos os simuladores em um estado saudável conhecido.'''
    simulation_registry.reset()
    yield


def create_simulator_app() -> FastAPI:
    '''Constrói a aplicação isolada de simulação de APIs.'''
    application = FastAPI(
        title='Simulador de APIs do IntegrationOps',
        description=(
            'APIs fictícias de pedidos, estoque e faturamento com modos '
            'controlados de falha.'
        ),
        version='0.1.0',
        lifespan=lifespan,
    )

    @application.get(
        '/health',
        tags=['Simulador'],
        summary='Verificar o processo do simulador',
    )
    async def simulator_health() -> dict[str, str]:
        return {'status': 'healthy', 'service': 'api-simulator'}

    application.include_router(order_router)
    application.include_router(inventory_router)
    application.include_router(billing_router)
    application.include_router(simulation_router)
    return application


app = create_simulator_app()
