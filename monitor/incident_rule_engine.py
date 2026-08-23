'''Abertura e recuperação automáticas baseadas em verificações consecutivas.'''

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import (
    HealthCheckStatus,
    IncidentEventType,
    IncidentSeverity,
    IncidentStatus,
)
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.models.incident_event import IncidentEvent
from app.repositories.health_check import HealthCheckRepository
from app.repositories.incident import IncidentRepository
from app.repositories.integration import IntegrationRepository
from monitor.incident_rules import highest_severity


@dataclass(frozen=True, slots=True)
class IncidentDecision:
    '''Resultado observável de uma avaliação das regras de incidente.'''

    integration_id: int
    consecutive_failures: int
    consecutive_successes: int
    failure_threshold: int
    recovery_threshold: int
    opened: bool = False
    resolved: bool = False
    duplicate_prevented: bool = False
    incident_code: str | None = None
    severity: IncidentSeverity | None = None


class IncidentRuleEngine:
    '''Avalia o ciclo do incidente em uma transação gerenciada pelo chamador.'''

    def __init__(
        self,
        *,
        failure_threshold: int | None = None,
        recovery_threshold: int | None = None,
        integration_repository: IntegrationRepository | None = None,
        health_check_repository: HealthCheckRepository | None = None,
        incident_repository: IncidentRepository | None = None,
    ) -> None:
        self._failure_threshold = (
            failure_threshold
            if failure_threshold is not None
            else settings.incident_failure_threshold
        )
        self._recovery_threshold = (
            recovery_threshold
            if recovery_threshold is not None
            else settings.incident_recovery_threshold
        )
        self._integration_repository = (
            integration_repository or IntegrationRepository()
        )
        self._health_check_repository = (
            health_check_repository or HealthCheckRepository()
        )
        self._incident_repository = (
            incident_repository or IncidentRepository()
        )

    def evaluate(
        self,
        session: Session,
        integration_id: int,
    ) -> IncidentDecision:
        '''Aplica as regras de abertura e recuperação automática.'''
        integration = self._integration_repository.get_for_update(
            session,
            integration_id,
        )
        if integration is None:
            raise LookupError(
                f'A integração {integration_id} não existe.',
            )

        latest_checks = self._health_check_repository.get_latest_for_integration(
            session,
            integration_id,
            limit=max(
                self._failure_threshold,
                self._recovery_threshold,
            ),
        )
        consecutive_failures = self._count_consecutive_failures(latest_checks)
        consecutive_successes = self._count_consecutive_successes(latest_checks)
        decision = IncidentDecision(
            integration_id=integration_id,
            consecutive_failures=consecutive_failures,
            consecutive_successes=consecutive_successes,
            failure_threshold=self._failure_threshold,
            recovery_threshold=self._recovery_threshold,
        )

        existing_incident = self._incident_repository.get_open_for_integration(
            session,
            integration_id,
        )
        if existing_incident is not None:
            if consecutive_successes >= self._recovery_threshold:
                recovery_count = (
                    'duas'
                    if self._recovery_threshold == 2
                    else str(self._recovery_threshold)
                )
                description = (
                    'Serviço recuperado após '
                    f'{recovery_count} verificações de saúde consecutivas '
                    'com sucesso.'
                )
                self._incident_repository.resolve(
                    session,
                    existing_incident,
                    resolved_at=datetime.now(UTC),
                    description=description,
                )
                return IncidentDecision(
                    integration_id=integration_id,
                    consecutive_failures=consecutive_failures,
                    consecutive_successes=consecutive_successes,
                    failure_threshold=self._failure_threshold,
                    recovery_threshold=self._recovery_threshold,
                    resolved=True,
                    incident_code=existing_incident.code,
                    severity=existing_incident.severity,
                )

            return IncidentDecision(
                integration_id=integration_id,
                consecutive_failures=consecutive_failures,
                consecutive_successes=consecutive_successes,
                failure_threshold=self._failure_threshold,
                recovery_threshold=self._recovery_threshold,
                duplicate_prevented=(
                    consecutive_failures >= self._failure_threshold
                ),
                incident_code=existing_incident.code,
                severity=existing_incident.severity,
            )

        if consecutive_failures < self._failure_threshold:
            return decision

        triggering_checks = latest_checks[:self._failure_threshold]
        severity = highest_severity(triggering_checks)
        last_error = triggering_checks[0]
        last_error_description = self._describe_last_error(last_error)
        incident_code = self._incident_repository.next_code(session)

        incident = Incident(
            code=incident_code,
            integration_id=integration_id,
            title=f'Falha na integração {integration.name}',
            description=(
                f'{self._failure_threshold} falhas consecutivas. '
                f'Último erro: {last_error_description}'
            ),
            severity=severity,
            status=IncidentStatus.OPEN,
            events=[
                IncidentEvent(
                    event_type=IncidentEventType.OPENED,
                    description=(
                        'Incidente aberto automaticamente após '
                        f'{self._failure_threshold} falhas consecutivas. '
                        f'Último erro: {last_error_description}'
                    ),
                ),
            ],
        )
        self._incident_repository.add(session, incident)
        return IncidentDecision(
            integration_id=integration_id,
            consecutive_failures=consecutive_failures,
            consecutive_successes=consecutive_successes,
            failure_threshold=self._failure_threshold,
            recovery_threshold=self._recovery_threshold,
            opened=True,
            incident_code=incident.code,
            severity=incident.severity,
        )

    @staticmethod
    def _count_consecutive_failures(
        health_checks: Sequence[HealthCheck],
    ) -> int:
        count = 0
        for health_check in health_checks:
            if health_check.status is not HealthCheckStatus.FAILED:
                break
            count += 1
        return count

    @staticmethod
    def _count_consecutive_successes(
        health_checks: Sequence[HealthCheck],
    ) -> int:
        count = 0
        for health_check in health_checks:
            if health_check.status is not HealthCheckStatus.SUCCESS:
                break
            count += 1
        return count

    @staticmethod
    def _describe_last_error(health_check: HealthCheck) -> str:
        message = health_check.error_message or 'Mensagem de erro não informada.'
        if health_check.http_status is not None:
            http_prefix = f'HTTP {health_check.http_status}'
            if message.startswith(http_prefix):
                return message
            return f'{http_prefix} - {message}'
        error_type = health_check.error_type or 'ERRO_DESCONHECIDO'
        return f'{error_type} - {message}'
