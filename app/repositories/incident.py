'''Persistence operations for incidents and their lifecycle.'''

from datetime import datetime

from sqlalchemy import Sequence, select
from sqlalchemy.orm import Session

from app.models.enums import IncidentEventType, IncidentStatus
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent


INCIDENT_CODE_SEQUENCE = Sequence('incident_code_seq')


class IncidentRepository:
    '''Find and create operational incidents.'''

    def get_open_for_integration(
        self,
        session: Session,
        integration_id: int,
    ) -> Incident | None:
        '''Return the open incident for an integration, when present.'''
        statement = select(Incident).where(
            Incident.integration_id == integration_id,
            Incident.status == IncidentStatus.OPEN,
        )
        return session.scalar(statement)

    def next_code(self, session: Session) -> str:
        '''Generate a concurrency-safe human-readable incident code.'''
        sequence_value = session.scalar(
            select(INCIDENT_CODE_SEQUENCE.next_value()),
        )
        if sequence_value is None:
            raise RuntimeError('Could not generate an incident code.')
        return f'INC-{sequence_value:04d}'

    def add(self, session: Session, incident: Incident) -> Incident:
        '''Add an incident and its related events to the transaction.'''
        session.add(incident)
        session.flush()
        return incident

    def resolve(
        self,
        session: Session,
        incident: Incident,
        *,
        resolved_at: datetime,
        description: str,
    ) -> Incident:
        '''Resolve an open incident and append its audit event atomically.'''
        if incident.status is not IncidentStatus.OPEN:
            raise ValueError('Only an open incident can be resolved.')

        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = resolved_at
        incident.events.append(
            IncidentEvent(
                event_type=IncidentEventType.RESOLVED,
                description=description,
            ),
        )
        session.flush()
        return incident
