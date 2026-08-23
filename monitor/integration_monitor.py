'''Periodic integration checker and health-check persistence process.'''

import argparse
import logging
from collections.abc import Callable, Sequence
from threading import Event

import httpx
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import configure_logging
from app.database.session import SessionLocal
from app.models.enums import HealthCheckStatus
from app.repositories.health_check import HealthCheckRepository
from app.repositories.integration import IntegrationRepository
from monitor.checker import IntegrationChecker
from monitor.contracts import HealthCheckResult, MonitoredIntegration
from monitor.integrations import (
    get_default_integration_specs,
    required_fields_by_name,
)
from monitor.incident_rule_engine import (
    IncidentDecision,
    IncidentRuleEngine,
)


LOGGER = logging.getLogger('integrationops.monitor')


class IntegrationMonitor:
    '''Coordinate configuration, HTTP checks and database persistence.'''

    def __init__(
        self,
        *,
        session_factory: Callable[[], Session] = SessionLocal,
        client_factory: Callable[[], httpx.Client] | None = None,
        interval_seconds: int | None = None,
        incident_rule_engine: IncidentRuleEngine | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._client_factory = client_factory or self._create_http_client
        self._interval_seconds = (
            interval_seconds
            if interval_seconds is not None
            else settings.monitor_interval_seconds
        )
        self._integration_repository = IntegrationRepository()
        self._health_check_repository = HealthCheckRepository()
        self._incident_rule_engine = (
            incident_rule_engine or IncidentRuleEngine()
        )
        self._stop_event = Event()

    @staticmethod
    def _create_http_client() -> httpx.Client:
        return httpx.Client(
            follow_redirects=False,
            headers={'User-Agent': 'IntegrationOps-Monitor/0.1'},
        )

    def run_once(self) -> list[HealthCheckResult]:
        '''Synchronize defaults, check all active integrations and persist.'''
        try:
            self._synchronize_default_integrations()
            integrations = self._load_active_integrations()
        except SQLAlchemyError:
            LOGGER.exception(
                'Database operation failed before health checks could run',
            )
            return []

        if not integrations:
            LOGGER.warning('No active integrations configured')
            return []

        LOGGER.info(
            'Monitoring cycle started',
            extra={'integration_count': len(integrations)},
        )
        results: list[HealthCheckResult] = []

        with self._client_factory() as client:
            checker = IntegrationChecker(
                client,
                timeout_seconds=settings.request_timeout_seconds,
                latency_threshold_ms=settings.monitor_latency_threshold_ms,
                expected_fields=required_fields_by_name(),
            )
            for integration in integrations:
                result = self._check_one(checker, integration)
                results.append(result)

        LOGGER.info(
            'Monitoring cycle completed',
            extra={'integration_count': len(results)},
        )
        return results

    def _check_one(
        self,
        checker: IntegrationChecker,
        integration: MonitoredIntegration,
    ) -> HealthCheckResult:
        LOGGER.info(
            'Checking integration',
            extra={
                'integration': integration.name,
                'endpoint': integration.endpoint,
            },
        )
        result = checker.check(integration)

        record_id: int | None = None
        try:
            record_id = self._persist_result(result)
        except SQLAlchemyError:
            LOGGER.exception(
                'Failed to persist health check',
                extra={
                    'integration': result.integration_name,
                    'endpoint': result.endpoint,
                    'status': result.status.value,
                    'error_type': 'DATABASE_ERROR',
                },
            )

        log_method = (
            LOGGER.info
            if result.status is HealthCheckStatus.SUCCESS
            else LOGGER.error
        )
        log_method(
            'Health check completed',
            extra={
                'integration': result.integration_name,
                'endpoint': result.endpoint,
                'http_status': result.http_status,
                'response_time_ms': result.response_time_ms,
                'status': result.status.value,
                'error_type': result.error_type,
                'record_id': record_id,
            },
        )

        if record_id is not None:
            try:
                decision = self._evaluate_incident(result.integration_id)
            except (SQLAlchemyError, LookupError):
                LOGGER.exception(
                    'Incident rule evaluation failed',
                    extra={
                        'integration': result.integration_name,
                        'endpoint': result.endpoint,
                        'error_type': 'INCIDENT_ENGINE_ERROR',
                    },
                )
            else:
                self._log_incident_decision(result, decision)
        return result

    def _synchronize_default_integrations(self) -> None:
        specs = get_default_integration_specs()
        with self._session_factory() as session:
            try:
                for spec in specs:
                    self._integration_repository.upsert(
                        session,
                        name=spec.name,
                        base_url=spec.base_url,
                        endpoint=spec.endpoint,
                        active=True,
                    )
                session.commit()
            except Exception:
                session.rollback()
                raise

    def _load_active_integrations(
        self,
    ) -> Sequence[MonitoredIntegration]:
        with self._session_factory() as session:
            integrations = self._integration_repository.list_active(session)
            return tuple(
                MonitoredIntegration.from_model(integration)
                for integration in integrations
            )

    def _persist_result(self, result: HealthCheckResult) -> int:
        with self._session_factory() as session:
            try:
                health_check = self._health_check_repository.add(
                    session,
                    result.to_model(),
                )
                record_id = health_check.id
                session.commit()
                return record_id
            except Exception:
                session.rollback()
                raise

    def _evaluate_incident(
        self,
        integration_id: int,
    ) -> IncidentDecision:
        with self._session_factory() as session:
            try:
                decision = self._incident_rule_engine.evaluate(
                    session,
                    integration_id,
                )
                session.commit()
                return decision
            except Exception:
                session.rollback()
                raise

    @staticmethod
    def _log_incident_decision(
        result: HealthCheckResult,
        decision: IncidentDecision,
    ) -> None:
        details = {
            'integration': result.integration_name,
            'endpoint': result.endpoint,
            'incident_code': decision.incident_code,
            'severity': (
                decision.severity.value
                if decision.severity is not None
                else None
            ),
            'consecutive_failures': decision.consecutive_failures,
            'consecutive_successes': decision.consecutive_successes,
            'failure_threshold': decision.failure_threshold,
            'recovery_threshold': decision.recovery_threshold,
            'duplicate_prevented': decision.duplicate_prevented,
        }

        if decision.opened:
            LOGGER.warning('Incident opened automatically', extra=details)
        elif decision.resolved:
            LOGGER.info('Incident resolved automatically', extra=details)
        elif decision.duplicate_prevented:
            LOGGER.info('Open incident already exists', extra=details)
        elif (
            decision.incident_code is not None
            and decision.consecutive_successes
        ):
            LOGGER.info('Consecutive successful recovery check', extra=details)
        elif decision.consecutive_failures:
            LOGGER.warning('Consecutive integration failure', extra=details)

    def run_forever(self) -> None:
        '''Run monitoring cycles until interrupted or explicitly stopped.'''
        LOGGER.info(
            'Integration monitor started',
            extra={'interval_seconds': self._interval_seconds},
        )
        try:
            while not self._stop_event.is_set():
                self.run_once()
                self._stop_event.wait(self._interval_seconds)
        except KeyboardInterrupt:
            LOGGER.info('Integration monitor interrupted')
        finally:
            LOGGER.info('Integration monitor stopped')

    def stop(self) -> None:
        '''Request a graceful stop before the next cycle.'''
        self._stop_event.set()


def positive_integer(value: str) -> int:
    '''Parse a strictly positive CLI integer.'''
    parsed_value = int(value)
    if parsed_value <= 0:
        raise argparse.ArgumentTypeError('value must be greater than zero')
    return parsed_value


def build_parser() -> argparse.ArgumentParser:
    '''Create the command-line interface for monitor operations.'''
    parser = argparse.ArgumentParser(
        description='Check and persist IntegrationOps API health.',
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run one monitoring cycle and exit.',
    )
    parser.add_argument(
        '--interval-seconds',
        type=positive_integer,
        default=None,
        help='Override the interval configured in the environment.',
    )
    return parser


def main() -> int:
    '''Run the monitor CLI and return a process exit code.'''
    args = build_parser().parse_args()
    configure_logging()
    monitor = IntegrationMonitor(interval_seconds=args.interval_seconds)

    if args.once:
        results = monitor.run_once()
        return 0 if results else 1

    monitor.run_forever()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
