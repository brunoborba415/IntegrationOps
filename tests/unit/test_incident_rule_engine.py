'''Testes unitários do ciclo automático de incidentes.'''

from types import SimpleNamespace

from app.models.enums import (
    HealthCheckStatus,
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from monitor.incident_rule_engine import IncidentRuleEngine


class FakeIntegrationRepository:
    def get_for_update(
        self,
        session: object,
        integration_id: int,
    ) -> SimpleNamespace:
        return SimpleNamespace(id=integration_id, name='Inventory API')


class FakeHealthCheckRepository:
    def __init__(self, checks: list[HealthCheck]) -> None:
        self.checks = checks

    def get_latest_for_integration(
        self,
        session: object,
        integration_id: int,
        *,
        limit: int,
    ) -> list[HealthCheck]:
        return self.checks[:limit]


class FakeIncidentRepository:
    def __init__(self, existing: Incident | None = None) -> None:
        self.existing = existing
        self.created: Incident | None = None
        self.next_code_calls = 0
        self.resolve_calls = 0

    def get_open_for_integration(
        self,
        session: object,
        integration_id: int,
    ) -> Incident | None:
        return self.existing

    def next_code(self, session: object) -> str:
        self.next_code_calls += 1
        return 'INC-0001'

    def add(self, session: object, incident: Incident) -> Incident:
        self.created = incident
        return incident

    def resolve(
        self,
        session: object,
        incident: Incident,
        *,
        resolved_at: object,
        description: str,
    ) -> Incident:
        self.resolve_calls += 1
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = resolved_at
        incident.events.append(
            IncidentEvent(
                event_type=IncidentEventType.RESOLVED,
                description=description,
            ),
        )
        return incident


def failed_check() -> HealthCheck:
    return HealthCheck(
        integration_id=1,
        http_status=503,
        response_time_ms=300,
        status=HealthCheckStatus.FAILED,
        error_type='SERVICE_UNAVAILABLE',
        error_message='HTTP 503 - Serviço indisponível.',
    )


def successful_check() -> HealthCheck:
    return HealthCheck(
        integration_id=1,
        http_status=200,
        response_time_ms=80,
        status=HealthCheckStatus.SUCCESS,
    )


def open_incident() -> Incident:
    return Incident(
        code='INC-0001',
        integration_id=1,
        title='Falha na integração Inventory API',
        description='3 falhas consecutivas.',
        severity=IncidentSeverity.HIGH,
        status=IncidentStatus.OPEN,
        events=[],
    )


def build_engine(
    checks: list[HealthCheck],
    incident_repository: FakeIncidentRepository,
) -> IncidentRuleEngine:
    return IncidentRuleEngine(
        failure_threshold=3,
        recovery_threshold=2,
        integration_repository=FakeIntegrationRepository(),
        health_check_repository=FakeHealthCheckRepository(checks),
        incident_repository=incident_repository,
    )


def test_opens_incident_after_three_consecutive_failures() -> None:
    repository = FakeIncidentRepository()
    engine = build_engine([failed_check() for _ in range(3)], repository)

    decision = engine.evaluate(object(), integration_id=1)

    assert decision.opened is True
    assert decision.incident_code == 'INC-0001'
    assert decision.severity is IncidentSeverity.HIGH
    assert repository.created is not None
    assert repository.created.status is IncidentStatus.OPEN
    assert repository.created.events[0].event_type is IncidentEventType.OPENED


def test_does_not_duplicate_an_open_incident() -> None:
    existing = open_incident()
    repository = FakeIncidentRepository(existing)
    engine = build_engine([failed_check() for _ in range(3)], repository)

    decision = engine.evaluate(object(), integration_id=1)

    assert decision.duplicate_prevented is True
    assert decision.incident_code == existing.code
    assert repository.created is None
    assert repository.next_code_calls == 0


def test_resolves_incident_after_two_consecutive_successes() -> None:
    existing = open_incident()
    repository = FakeIncidentRepository(existing)
    engine = build_engine([successful_check(), successful_check()], repository)

    decision = engine.evaluate(object(), integration_id=1)

    assert decision.resolved is True
    assert decision.consecutive_successes == 2
    assert repository.resolve_calls == 1
    assert existing.status is IncidentStatus.RESOLVED
    assert existing.resolved_at is not None
    assert existing.events[-1].event_type is IncidentEventType.RESOLVED
    assert 'duas verificações' in existing.events[-1].description
