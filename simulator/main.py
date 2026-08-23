'''FastAPI entry point for Order, Inventory and Billing simulators.'''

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
    '''Start every simulator in a known healthy state.'''
    simulation_registry.reset()
    yield


def create_simulator_app() -> FastAPI:
    '''Build the isolated API simulator application.'''
    application = FastAPI(
        title='IntegrationOps API Simulator',
        description=(
            'Fictitious Order, Inventory and Billing APIs with controlled '
            'failure modes.'
        ),
        version='0.1.0',
        lifespan=lifespan,
    )

    @application.get(
        '/health',
        tags=['Simulator'],
        summary='Check the simulator process',
    )
    async def simulator_health() -> dict[str, str]:
        return {'status': 'healthy', 'service': 'api-simulator'}

    application.include_router(order_router)
    application.include_router(inventory_router)
    application.include_router(billing_router)
    application.include_router(simulation_router)
    return application


app = create_simulator_app()

