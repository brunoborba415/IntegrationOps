'''Fixtures determinísticas compartilhadas pela suíte de testes.'''

from datetime import UTC, datetime, timedelta

import pytest

from app.models.enums import (
    HealthCheckStatus,
    IncidentSeverity,
    IncidentStatus,
)
from app.schemas.health_check import HealthCheckResponse
from app.schemas.incident import IncidentResponse
from app.schemas.integration import IntegrationReference, IntegrationResponse
from app.schemas.metrics import (
    IncidentCountMetrics,
    IntegrationMetrics,
    LatencyMetrics,
    MetricsResponse,
    SystemMetrics,
)
from dashboard.api_client import DashboardData
from monitor.contracts import MonitoredIntegration


NOW = datetime(2026, 8, 23, 15, 0, tzinfo=UTC)


@pytest.fixture
def monitored_integration() -> MonitoredIntegration:
    '''Integração de estoque usada nos testes do verificador.'''
    return MonitoredIntegration(
        id=1,
        name='Inventory API',
        base_url='http://simulator.test',
        endpoint='/inventory/SKU-100234',
    )


@pytest.fixture
def dashboard_data() -> DashboardData:
    '''Snapshot completo sem dependências de rede ou banco.'''
    inventory = IntegrationResponse(
        id=1,
        name='Inventory API',
        endpoint='/inventory/SKU-100234',
        base_url='http://simulator.test',
        active=True,
        created_at=NOW - timedelta(days=10),
    )
    billing = IntegrationResponse(
        id=2,
        name='Billing API',
        endpoint='/billing/INV-1001',
        base_url='http://simulator.test',
        active=True,
        created_at=NOW - timedelta(days=10),
    )
    inventory_reference = IntegrationReference(
        id=inventory.id,
        name=inventory.name,
        endpoint=inventory.endpoint,
    )
    billing_reference = IntegrationReference(
        id=billing.id,
        name=billing.name,
        endpoint=billing.endpoint,
    )

    health_checks = (
        HealthCheckResponse(
            id=3,
            integration_id=inventory.id,
            integration=inventory_reference,
            checked_at=NOW,
            http_status=200,
            response_time_ms=80,
            status=HealthCheckStatus.SUCCESS,
            error_type=None,
            error_message=None,
            payload_summary=None,
        ),
        HealthCheckResponse(
            id=2,
            integration_id=billing.id,
            integration=billing_reference,
            checked_at=NOW - timedelta(minutes=1),
            http_status=500,
            response_time_ms=160,
            status=HealthCheckStatus.FAILED,
            error_type='INTERNAL_SERVER_ERROR',
            error_message='HTTP 500 - Erro interno da integração.',
            payload_summary={'payload_type': 'object'},
        ),
    )
    open_incidents = (
        IncidentResponse(
            id=1,
            code='INC-0001',
            integration_id=inventory.id,
            integration=inventory_reference,
            title='Falha na integração Inventory API',
            description='3 falhas consecutivas.',
            severity=IncidentSeverity.HIGH,
            status=IncidentStatus.OPEN,
            opened_at=NOW - timedelta(minutes=30),
            resolved_at=None,
        ),
    )
    no_incidents = IncidentCountMetrics(total=0, open=0, resolved=0)
    metrics = MetricsResponse(
        generated_at=NOW,
        system=SystemMetrics(
            total_health_checks=100,
            successful_health_checks=75,
            availability_percentage=75.0,
            average_response_time_ms=120.0,
            mttr_minutes=30.0,
            incidents=IncidentCountMetrics(total=1, open=1, resolved=0),
        ),
        integrations=[
            IntegrationMetrics(
                integration_id=inventory.id,
                integration_name=inventory.name,
                active=True,
                total_health_checks=50,
                successful_health_checks=50,
                availability_percentage=100.0,
                latency=LatencyMetrics(
                    average_ms=80.0,
                    minimum_ms=60,
                    maximum_ms=100,
                ),
                incidents=IncidentCountMetrics(total=1, open=1, resolved=0),
            ),
            IntegrationMetrics(
                integration_id=billing.id,
                integration_name=billing.name,
                active=True,
                total_health_checks=50,
                successful_health_checks=25,
                availability_percentage=50.0,
                latency=LatencyMetrics(
                    average_ms=160.0,
                    minimum_ms=100,
                    maximum_ms=220,
                ),
                incidents=no_incidents,
            ),
        ],
    )
    return DashboardData(
        metrics=metrics,
        integrations=(inventory, billing),
        health_checks=health_checks,
        open_incidents=open_incidents,
    )
