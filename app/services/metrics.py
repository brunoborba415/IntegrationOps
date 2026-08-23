'''Composição e normalização das métricas operacionais.'''

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.repositories.metrics import MetricsRepository
from app.schemas.metrics import (
    IncidentCountMetrics,
    IntegrationMetrics,
    LatencyMetrics,
    MetricsResponse,
    SystemMetrics,
)


class MetricsService:
    '''Transforma agregações do banco em indicadores da API.'''

    def __init__(self, repository: MetricsRepository | None = None) -> None:
        self._repository = repository or MetricsRepository()

    def calculate(self, session: Session) -> MetricsResponse:
        '''Calcula métricas gerais e por integração.'''
        health_summary = self._repository.get_health_summary(session)
        incident_summary = self._repository.get_incident_summary(session)
        health_by_integration = (
            self._repository.list_health_by_integration(session)
        )
        incidents_by_integration = {
            item.integration_id: item
            for item in self._repository.list_incidents_by_integration(session)
        }

        integrations = []
        for health in health_by_integration:
            incident = incidents_by_integration.get(health.integration_id)
            incident_counts = IncidentCountMetrics(
                total=incident.total if incident is not None else 0,
                open=incident.open if incident is not None else 0,
                resolved=incident.resolved if incident is not None else 0,
            )
            integrations.append(
                IntegrationMetrics(
                    integration_id=health.integration_id,
                    integration_name=health.integration_name,
                    active=health.active,
                    total_health_checks=health.total_checks,
                    successful_health_checks=health.successful_checks,
                    availability_percentage=self._availability_percentage(
                        health.successful_checks,
                        health.total_checks,
                    ),
                    latency=LatencyMetrics(
                        average_ms=self._round_optional(
                            health.average_response_time_ms,
                        ),
                        minimum_ms=health.minimum_response_time_ms,
                        maximum_ms=health.maximum_response_time_ms,
                    ),
                    incidents=incident_counts,
                ),
            )

        return MetricsResponse(
            generated_at=datetime.now(UTC),
            system=SystemMetrics(
                total_health_checks=health_summary.total_checks,
                successful_health_checks=health_summary.successful_checks,
                availability_percentage=self._availability_percentage(
                    health_summary.successful_checks,
                    health_summary.total_checks,
                ),
                average_response_time_ms=self._round_optional(
                    health_summary.average_response_time_ms,
                ),
                mttr_minutes=self._round_optional(
                    (
                        incident_summary.mttr_seconds / 60
                        if incident_summary.mttr_seconds is not None
                        else None
                    ),
                ),
                incidents=IncidentCountMetrics(
                    total=incident_summary.total,
                    open=incident_summary.open,
                    resolved=incident_summary.resolved,
                ),
            ),
            integrations=integrations,
        )

    @staticmethod
    def _availability_percentage(
        successful_checks: int,
        total_checks: int,
    ) -> float | None:
        if total_checks == 0:
            return None
        return round((successful_checks / total_checks) * 100, 2)

    @staticmethod
    def _round_optional(value: float | None) -> float | None:
        return round(value, 2) if value is not None else None
