'''Endpoints de consulta de incidentes.'''

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.api.dependencies import SessionDependency
from app.models.enums import IncidentSeverity, IncidentStatus
from app.repositories.incident import IncidentRepository
from app.schemas.common import Page
from app.schemas.incident import IncidentDetailResponse, IncidentResponse


router = APIRouter(prefix='/incidents', tags=['Incidentes'])
repository = IncidentRepository()


@router.get(
    '',
    response_model=Page[IncidentResponse],
    summary='Listar incidentes operacionais',
)
def list_incidents(
    session: SessionDependency,
    incident_status: Annotated[
        IncidentStatus | None,
        Query(alias='status'),
    ] = None,
    severity: IncidentSeverity | None = None,
    integration: Annotated[
        str | None,
        Query(min_length=1, max_length=120, pattern=r'.*\S.*'),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[IncidentResponse]:
    '''Retorna incidentes filtrados por ciclo de vida, impacto ou integração.'''
    incidents, total = repository.list_paginated(
        session,
        incident_status=incident_status,
        severity=severity,
        integration_name=integration,
        limit=limit,
        offset=offset,
    )
    return Page[IncidentResponse](
        items=[
            IncidentResponse.model_validate(incident)
            for incident in incidents
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    '/{incident_id}',
    response_model=IncidentDetailResponse,
    responses={404: {'description': 'Incidente não encontrado'}},
    summary='Consultar incidente e sua linha do tempo',
)
def get_incident(
    incident_id: Annotated[int, Path(gt=0)],
    session: SessionDependency,
) -> IncidentDetailResponse:
    '''Retorna um incidente com sua integração e eventos de auditoria.'''
    incident = repository.get_by_id_with_details(session, incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Incidente {incident_id} não encontrado.',
        )
    return IncidentDetailResponse.model_validate(incident)
