'''Testes unitários do verificador HTTP.'''

import httpx

from app.models.enums import HealthCheckStatus
from monitor.checker import IntegrationChecker
from monitor.contracts import MonitoredIntegration


EXPECTED_FIELDS = {
    'Inventory API': frozenset(
        {'sku', 'available_quantity', 'reserved_quantity', 'warehouse'},
    ),
}


def build_checker(handler: httpx.MockTransport) -> tuple[IntegrationChecker, httpx.Client]:
    client = httpx.Client(transport=handler)
    checker = IntegrationChecker(
        client,
        timeout_seconds=1.0,
        latency_threshold_ms=2_000,
        expected_fields=EXPECTED_FIELDS,
    )
    return checker, client


def test_successful_monitoring(
    monitored_integration: MonitoredIntegration,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            request=request,
            json={
                'sku': 'SKU-100234',
                'available_quantity': 18,
                'reserved_quantity': 2,
                'warehouse': 'SP-01',
            },
        )

    checker, client = build_checker(httpx.MockTransport(handler))
    with client:
        result = checker.check(monitored_integration)

    assert result.status is HealthCheckStatus.SUCCESS
    assert result.http_status == 200
    assert result.error_type is None
    assert result.error_message is None
    assert result.response_time_ms >= 0


def test_timeout_is_classified_for_troubleshooting(
    monitored_integration: MonitoredIntegration,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout('timeout simulado', request=request)

    checker, client = build_checker(httpx.MockTransport(handler))
    with client:
        result = checker.check(monitored_integration)

    assert result.status is HealthCheckStatus.FAILED
    assert result.http_status is None
    assert result.error_type == 'TIMEOUT'
    assert result.error_message is not None
    assert '1s' in result.error_message


def test_http_500_is_classified_as_internal_error(
    monitored_integration: MonitoredIntegration,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            500,
            request=request,
            json={'detail': 'erro simulado'},
        )

    checker, client = build_checker(httpx.MockTransport(handler))
    with client:
        result = checker.check(monitored_integration)

    assert result.status is HealthCheckStatus.FAILED
    assert result.http_status == 500
    assert result.error_type == 'INTERNAL_SERVER_ERROR'
    assert result.error_message is not None
    assert result.error_message.startswith('HTTP 500')
    assert result.payload_summary == {
        'payload_type': 'object',
        'keys': ['detail'],
        'field_count': 1,
    }
