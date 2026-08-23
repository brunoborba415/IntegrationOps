'''Operações de persistência dos incidentes e seu ciclo de vida.'''

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Sequence as SQLSequence
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import (
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.models.integration import Integration


INCIDENT_CODE_SEQUENCE = SQLSequence('incident_code_seq')


class IncidentRepository:
    '''Localiza e cria incidentes operacionais.'''

    def get_open_for_integration(
        self,
        session: Session,
        integration_id: int,
    ) -> Incident | None:
        '''Retorna o incidente aberto de uma integração, quando existente.'''
        statement = select(Incident).where(
            Incident.integration_id == integration_id,
            Incident.status == IncidentStatus.OPEN,
        )
        return session.scalar(statement)

    def list_paginated(
        self,
        session: Session,
        *,
        incident_status: IncidentStatus | None,
        severity: IncidentSeverity | None,
        integration_name: str | None,
        limit: int,
        offset: int,
    ) -> tuple[Sequence[Incident], int]:
        '''Retorna incidentes filtrados em ordem inversa de abertura.'''
        filters = []
        if incident_status is not None:
            filters.append(Incident.status == incident_status)
        if severity is not None:
            filters.append(Incident.severity == severity)
        if integration_name:
            filters.append(
                Integration.name.icontains(
                    integration_name.strip(),
                    autoescape=True,
                ),
            )

        total = session.scalar(
            select(func.count())
            .select_from(Incident)
            .join(Incident.integration)
            .where(*filters),
        )
        statement = (
            select(Incident)
            .join(Incident.integration)
            .where(*filters)
            .options(selectinload(Incident.integration))
            .order_by(Incident.opened_at.desc(), Incident.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return session.scalars(statement).all(), int(total or 0)

    def get_by_id_with_details(
        self,
        session: Session,
        incident_id: int,
    ) -> Incident | None:
        '''Retorna um incidente com integração e linha do tempo carregadas.'''
        statement = (
            select(Incident)
            .where(Incident.id == incident_id)
            .options(
                selectinload(Incident.integration),
                selectinload(Incident.events),
            )
        )
        return session.scalar(statement)

    def next_code(self, session: Session) -> str:
        '''Gera um código legível e seguro em cenários concorrentes.'''
        sequence_value = session.scalar(
            select(INCIDENT_CODE_SEQUENCE.next_value()),
        )
        if sequence_value is None:
            raise RuntimeError('Não foi possível gerar o código do incidente.')
        return f'INC-{sequence_value:04d}'

    def add(self, session: Session, incident: Incident) -> Incident:
        '''Adiciona um incidente e seus eventos à transação.'''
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
        '''Resolve um incidente e adiciona seu evento de forma atômica.'''
        if incident.status is not IncidentStatus.OPEN:
            raise ValueError('Somente um incidente aberto pode ser resolvido.')

        resolution_timestamp = resolved_at
        if (
            incident.opened_at is not None
            and resolution_timestamp < incident.opened_at
        ):
            resolution_timestamp = incident.opened_at

        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = resolution_timestamp
        incident.events.append(
            IncidentEvent(
                event_type=IncidentEventType.RESOLVED,
                description=description,
            ),
        )
        session.flush()
        return incident
