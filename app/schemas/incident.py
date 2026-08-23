'''Contratos de resposta dos incidentes.'''

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.schemas.integration import IntegrationReference


class IncidentEventResponse(BaseModel):
    '''Registro auditável da linha do tempo do incidente.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: IncidentEventType
    description: str
    created_at: datetime


class IncidentResponse(BaseModel):
    '''Resumo do incidente retornado pelos endpoints de coleção.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    integration_id: int
    integration: IntegrationReference
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus
    opened_at: datetime
    resolved_at: datetime | None


class IncidentDetailResponse(IncidentResponse):
    '''Detalhes do incidente com causa raiz e linha do tempo completa.'''

    root_cause: str | None
    events: list[IncidentEventResponse]
