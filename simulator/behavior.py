'''Dispatcher de comportamento reutilizável pelas integrações simuladas.'''

import asyncio
from http import HTTPStatus

from fastapi import HTTPException, Response
from fastapi.responses import JSONResponse

from simulator.state import (
    IntegrationName,
    SimulationMode,
    simulation_registry,
)


ERROR_RESPONSES = {
    SimulationMode.AUTH_ERROR: (
        HTTPStatus.UNAUTHORIZED,
        'AUTHENTICATION_ERROR',
        'As credenciais informadas são inválidas ou expiraram.',
    ),
    SimulationMode.INVALID_PAYLOAD: (
        HTTPStatus.BAD_REQUEST,
        'INVALID_PAYLOAD',
        'O payload da requisição não corresponde ao contrato esperado.',
    ),
    SimulationMode.INTERNAL_ERROR: (
        HTTPStatus.INTERNAL_SERVER_ERROR,
        'INTERNAL_ERROR',
        'A integração falhou durante o processamento da requisição.',
    ),
    SimulationMode.UNAVAILABLE: (
        HTTPStatus.SERVICE_UNAVAILABLE,
        'SERVICE_UNAVAILABLE',
        'A integração está temporariamente indisponível.',
    ),
    SimulationMode.TIMEOUT: (
        HTTPStatus.GATEWAY_TIMEOUT,
        'UPSTREAM_TIMEOUT',
        'A operação simulada excedeu o tempo limite de processamento.',
    ),
}


async def apply_simulated_behavior(
    integration: IntegrationName,
) -> Response | None:
    '''Aplica atraso, conteúdo malformado ou falha HTTP à integração.'''
    state = simulation_registry.get(integration)

    if state.delay_ms:
        await asyncio.sleep(state.delay_ms / 1_000)

    if state.mode in {
        SimulationMode.NORMAL,
        SimulationMode.HIGH_LATENCY,
    }:
        return None

    if state.mode is SimulationMode.INVALID_JSON:
        return Response(
            content='{invalid-json-response',
            media_type='application/json',
            status_code=HTTPStatus.OK,
        )

    if state.mode is SimulationMode.UNEXPECTED_PAYLOAD:
        return JSONResponse(
            content={
                'result': 'unexpected',
                'source': integration.value,
            },
            status_code=HTTPStatus.OK,
        )

    status_code, error_type, message = ERROR_RESPONSES[state.mode]
    headers = (
        {'WWW-Authenticate': 'Bearer'}
        if state.mode is SimulationMode.AUTH_ERROR
        else None
    )
    raise HTTPException(
        status_code=status_code,
        detail={
            'error_type': error_type,
            'message': message,
            'integration': integration.value,
        },
        headers=headers,
    )
