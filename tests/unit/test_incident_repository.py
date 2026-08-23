'''Testes unitários das transições persistidas pelo repositório de incidentes.'''

from datetime import UTC, datetime

from app.models.enums import (
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.models.incident import Incident
from app.repositories.incident import IncidentRepository


class FakeSession:
    def __init__(self) -> None:
        self.flush_calls = 0

    def flush(self) -> None:
        self.flush_calls += 1


def test_resolve_records_timestamp_and_audit_event() -> None:
    incident = Incident(
        code='INC-0001',
        integration_id=1,
        title='Falha na integração Inventory API',
        description='3 falhas consecutivas.',
        severity=IncidentSeverity.HIGH,
        status=IncidentStatus.OPEN,
        events=[],
    )
    resolved_at = datetime(2026, 8, 23, 15, 0, tzinfo=UTC)
    session = FakeSession()

    IncidentRepository().resolve(
        session,
        incident,
        resolved_at=resolved_at,
        description='Serviço recuperado após duas verificações.',
    )

    assert incident.status is IncidentStatus.RESOLVED
    assert incident.resolved_at == resolved_at
    assert incident.events[0].event_type is IncidentEventType.RESOLVED
    assert session.flush_calls == 1


def test_resolve_preserves_timestamp_invariant_after_clock_adjustment() -> None:
    opened_at = datetime(2026, 8, 23, 15, 5, tzinfo=UTC)
    incident = Incident(
        code='INC-0002',
        integration_id=1,
        title='Falha na integração Inventory API',
        description='3 falhas consecutivas.',
        severity=IncidentSeverity.HIGH,
        status=IncidentStatus.OPEN,
        opened_at=opened_at,
        events=[],
    )
    adjusted_clock_time = datetime(2026, 8, 23, 15, 0, tzinfo=UTC)

    IncidentRepository().resolve(
        FakeSession(),
        incident,
        resolved_at=adjusted_clock_time,
        description='Serviço recuperado após duas verificações.',
    )

    assert incident.resolved_at == opened_at
