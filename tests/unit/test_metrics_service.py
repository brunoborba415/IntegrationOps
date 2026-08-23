'''Testes unitários das fórmulas de métricas operacionais.'''

import pytest

from app.repositories.metrics import (
    HealthSummaryAggregate,
    IncidentSummaryAggregate,
    IntegrationHealthAggregate,
    IntegrationIncidentAggregate,
)
from app.services.metrics import MetricsService
from app.schemas.metrics import MetricsResponse


class FakeMetricsRepository:
    def get_health_summary(self, session: object) -> HealthSummaryAggregate:
        return HealthSummaryAggregate(
            total_checks=100,
            successful_checks=75,
            average_response_time_ms=120.456,
        )

    def get_incident_summary(self, session: object) -> IncidentSummaryAggregate:
        return IncidentSummaryAggregate(
            total=4,
            open=1,
            resolved=3,
            mttr_seconds=5_400.0,
        )

    def list_health_by_integration(
        self,
        session: object,
    ) -> tuple[IntegrationHealthAggregate, ...]:
        return (
            IntegrationHealthAggregate(
                integration_id=1,
                integration_name='Inventory API',
                active=True,
                total_checks=20,
                successful_checks=18,
                average_response_time_ms=99.999,
                minimum_response_time_ms=50,
                maximum_response_time_ms=200,
            ),
        )

    def list_incidents_by_integration(
        self,
        session: object,
    ) -> tuple[IntegrationIncidentAggregate, ...]:
        return (
            IntegrationIncidentAggregate(
                integration_id=1,
                total=4,
                open=1,
                resolved=3,
            ),
        )


@pytest.fixture
def metrics() -> MetricsResponse:
    return MetricsService(FakeMetricsRepository()).calculate(object())


def test_calculates_availability_percentage(metrics: MetricsResponse) -> None:
    assert metrics.system.availability_percentage == 75.0
    assert metrics.integrations[0].availability_percentage == 90.0


def test_calculates_mttr_in_minutes(metrics: MetricsResponse) -> None:
    assert metrics.system.mttr_minutes == 90.0


def test_returns_latency_and_incident_aggregates(metrics: MetricsResponse) -> None:
    assert metrics.system.average_response_time_ms == 120.46
    assert metrics.integrations[0].latency.average_ms == 100.0
    assert metrics.integrations[0].incidents.open == 1
