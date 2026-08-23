'''Endpoints de consulta das integrações monitoradas.'''

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import SessionDependency
from app.repositories.integration import IntegrationRepository
from app.schemas.common import Page
from app.schemas.integration import IntegrationResponse


router = APIRouter(prefix='/integrations', tags=['Integrações'])
repository = IntegrationRepository()


@router.get(
    '',
    response_model=Page[IntegrationResponse],
    summary='Listar integrações monitoradas',
)
def list_integrations(
    session: SessionDependency,
    active: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[IntegrationResponse]:
    '''Retorna integrações com filtro opcional por estado ativo.'''
    integrations, total = repository.list_paginated(
        session,
        active=active,
        limit=limit,
        offset=offset,
    )
    return Page[IntegrationResponse](
        items=[
            IntegrationResponse.model_validate(integration)
            for integration in integrations
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
