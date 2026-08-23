'''Operational endpoints used to control demonstration scenarios.'''

from fastapi import APIRouter

from simulator.schemas import SimulationStateResponse, SimulationUpdate
from simulator.state import (
    IntegrationName,
    SimulationMode,
    SimulationState,
    simulation_registry,
)


router = APIRouter(prefix='/simulation', tags=['Simulation Control'])


def to_response(state: SimulationState) -> SimulationStateResponse:
    '''Convert immutable internal state into its public contract.'''
    return SimulationStateResponse.model_validate(
        state,
        from_attributes=True,
    )


@router.get(
    '/status',
    response_model=list[SimulationStateResponse],
    summary='List active simulation modes',
)
async def get_simulation_status() -> list[SimulationStateResponse]:
    '''Return the current behavior of every simulated integration.'''
    return [to_response(state) for state in simulation_registry.all()]


@router.post(
    '/reset',
    response_model=list[SimulationStateResponse],
    summary='Restore all integrations',
)
async def reset_all_simulations() -> list[SimulationStateResponse]:
    '''Restore every API to normal behavior.'''
    return [to_response(state) for state in simulation_registry.reset()]


@router.post(
    '/{integration}/mode',
    response_model=SimulationStateResponse,
    summary='Configure an integration behavior',
)
async def set_simulation_mode(
    integration: IntegrationName,
    update: SimulationUpdate,
) -> SimulationStateResponse:
    '''Activate any supported behavior and optional artificial delay.'''
    state = simulation_registry.set(
        integration=integration,
        mode=update.mode,
        delay_ms=update.delay_ms,
    )
    return to_response(state)


@router.post(
    '/{integration}/failure',
    response_model=SimulationStateResponse,
    summary='Simulate service unavailability',
)
async def simulate_failure(
    integration: IntegrationName,
) -> SimulationStateResponse:
    '''Convenience endpoint for the main incident demonstration flow.'''
    state = simulation_registry.set(
        integration=integration,
        mode=SimulationMode.UNAVAILABLE,
    )
    return to_response(state)


@router.post(
    '/{integration}/recovery',
    response_model=SimulationStateResponse,
    summary='Restore one integration',
)
async def simulate_recovery(
    integration: IntegrationName,
) -> SimulationStateResponse:
    '''Return one integration to normal responses.'''
    state = simulation_registry.set(
        integration=integration,
        mode=SimulationMode.NORMAL,
    )
    return to_response(state)

