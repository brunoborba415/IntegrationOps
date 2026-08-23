'''Incident API response contracts.'''

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.schemas.integration import IntegrationReference


class IncidentEventResponse(BaseModel):
    '''Auditable incident timeline entry.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: IncidentEventType
    description: str
    created_at: datetime


class IncidentResponse(BaseModel):
    '''Incident summary returned by collection endpoints.'''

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
    '''Incident details including root cause and complete timeline.'''

    root_cause: str | None
    events: list[IncidentEventResponse]

