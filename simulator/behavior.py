'''Reusable behavior dispatcher for all simulated integrations.'''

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
        'The supplied API credentials are invalid or expired.',
    ),
    SimulationMode.INVALID_PAYLOAD: (
        HTTPStatus.BAD_REQUEST,
        'INVALID_PAYLOAD',
        'The request payload does not match the expected contract.',
    ),
    SimulationMode.INTERNAL_ERROR: (
        HTTPStatus.INTERNAL_SERVER_ERROR,
        'INTERNAL_ERROR',
        'The integration failed while processing the request.',
    ),
    SimulationMode.UNAVAILABLE: (
        HTTPStatus.SERVICE_UNAVAILABLE,
        'SERVICE_UNAVAILABLE',
        'The integration is temporarily unavailable.',
    ),
    SimulationMode.TIMEOUT: (
        HTTPStatus.GATEWAY_TIMEOUT,
        'UPSTREAM_TIMEOUT',
        'The simulated operation exceeded its processing deadline.',
    ),
}


async def apply_simulated_behavior(
    integration: IntegrationName,
) -> Response | None:
    '''Apply delay, malformed content or an HTTP failure for an integration.'''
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

