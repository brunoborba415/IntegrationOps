'''Endpoints operacionais para controlar os cenários de demonstração.'''

from fastapi import APIRouter

from simulator.schemas import SimulationStateResponse, SimulationUpdate
from simulator.state import (
    IntegrationName,
    SimulationMode,
    SimulationState,
    simulation_registry,
)


router = APIRouter(prefix='/simulation', tags=['Controle da simulação'])


def to_response(state: SimulationState) -> SimulationStateResponse:
    '''Converte o estado interno imutável para o contrato público.'''
    return SimulationStateResponse.model_validate(
        state,
        from_attributes=True,
    )


@router.get(
    '/status',
    response_model=list[SimulationStateResponse],
    summary='Listar modos de simulação ativos',
)
async def get_simulation_status() -> list[SimulationStateResponse]:
    '''Retorna o comportamento atual de cada integração simulada.'''
    return [to_response(state) for state in simulation_registry.all()]


@router.post(
    '/reset',
    response_model=list[SimulationStateResponse],
    summary='Restaurar todas as integrações',
)
async def reset_all_simulations() -> list[SimulationStateResponse]:
    '''Restaura todas as APIs para o comportamento normal.'''
    return [to_response(state) for state in simulation_registry.reset()]


@router.post(
    '/{integration}/mode',
    response_model=SimulationStateResponse,
    summary='Configurar o comportamento de uma integração',
)
async def set_simulation_mode(
    integration: IntegrationName,
    update: SimulationUpdate,
) -> SimulationStateResponse:
    '''Ativa um comportamento suportado e um atraso artificial opcional.'''
    state = simulation_registry.set(
        integration=integration,
        mode=update.mode,
        delay_ms=update.delay_ms,
    )
    return to_response(state)


@router.post(
    '/{integration}/failure',
    response_model=SimulationStateResponse,
    summary='Simular indisponibilidade do serviço',
)
async def simulate_failure(
    integration: IntegrationName,
) -> SimulationStateResponse:
    '''Endpoint simplificado para o fluxo principal de demonstração.'''
    state = simulation_registry.set(
        integration=integration,
        mode=SimulationMode.UNAVAILABLE,
    )
    return to_response(state)


@router.post(
    '/{integration}/recovery',
    response_model=SimulationStateResponse,
    summary='Restaurar uma integração',
)
async def simulate_recovery(
    integration: IntegrationName,
) -> SimulationStateResponse:
    '''Restaura as respostas normais de uma integração.'''
    state = simulation_registry.set(
        integration=integration,
        mode=SimulationMode.NORMAL,
    )
    return to_response(state)
