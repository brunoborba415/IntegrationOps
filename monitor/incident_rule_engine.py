'''Automatic incident opening after consecutive integration failures.'''

from dataclasses import dataclass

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
    '''Observable result of one incident-rule evaluation.'''

    integration_id: int
    consecutive_failures: int
    threshold: int
    opened: bool = False
    duplicate_prevented: bool = False
    incident_code: str | None = None
    severity: IncidentSeverity | None = None


class IncidentRuleEngine:
    '''Evaluate opening rules inside a caller-managed transaction.'''

    def __init__(
        self,
        *,
        failure_threshold: int | None = None,
        integration_repository: IntegrationRepository | None = None,
        health_check_repository: HealthCheckRepository | None = None,
        incident_repository: IncidentRepository | None = None,
    ) -> None:
        self._failure_threshold = (
            failure_threshold
            if failure_threshold is not None
            else settings.incident_failure_threshold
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
        '''Open one incident when the newest checks reach the threshold.'''
        integration = self._integration_repository.get_for_update(
            session,
            integration_id,
        )
        if integration is None:
            raise LookupError(
                f'Integration {integration_id} does not exist.',
            )

        latest_checks = self._health_check_repository.get_latest_for_integration(
            session,
            integration_id,
            limit=self._failure_threshold,
        )
        consecutive_failures = self._count_consecutive_failures(latest_checks)
        decision = IncidentDecision(
            integration_id=integration_id,
            consecutive_failures=consecutive_failures,
            threshold=self._failure_threshold,
        )
        if consecutive_failures < self._failure_threshold:
            return decision

        existing_incident = self._incident_repository.get_open_for_integration(
            session,
            integration_id,
        )
        if existing_incident is not None:
            return IncidentDecision(
                integration_id=integration_id,
                consecutive_failures=consecutive_failures,
                threshold=self._failure_threshold,
                duplicate_prevented=True,
                incident_code=existing_incident.code,
                severity=existing_incident.severity,
            )

        triggering_checks = latest_checks[:self._failure_threshold]
        severity = highest_severity(triggering_checks)
        last_error = triggering_checks[0]
        last_error_description = self._describe_last_error(last_error)
        incident_code = self._incident_repository.next_code(session)

        incident = Incident(
            code=incident_code,
            integration_id=integration_id,
            title=f'{integration.name} integration failure',
            description=(
                f'{self._failure_threshold} consecutive failures. '
                f'Last error: {last_error_description}'
            ),
            severity=severity,
            status=IncidentStatus.OPEN,
            events=[
                IncidentEvent(
                    event_type=IncidentEventType.OPENED,
                    description=(
                        'Incident opened automatically after '
                        f'{self._failure_threshold} consecutive failures. '
                        f'Last error: {last_error_description}'
                    ),
                ),
            ],
        )
        self._incident_repository.add(session, incident)
        return IncidentDecision(
            integration_id=integration_id,
            consecutive_failures=consecutive_failures,
            threshold=self._failure_threshold,
            opened=True,
            incident_code=incident.code,
            severity=incident.severity,
        )

    @staticmethod
    def _count_consecutive_failures(
        health_checks: list[HealthCheck] | tuple[HealthCheck, ...],
    ) -> int:
        count = 0
        for health_check in health_checks:
            if health_check.status is not HealthCheckStatus.FAILED:
                break
            count += 1
        return count

    @staticmethod
    def _describe_last_error(health_check: HealthCheck) -> str:
        message = health_check.error_message or 'No error message provided.'
        if health_check.http_status is not None:
            http_prefix = f'HTTP {health_check.http_status}'
            if message.startswith(http_prefix):
                return message
            return f'{http_prefix} - {message}'
        error_type = health_check.error_type or 'UNKNOWN_ERROR'
        return f'{error_type} - {message}'
