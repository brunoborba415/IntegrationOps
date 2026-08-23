'''HTTP health checker and troubleshooting-oriented failure classification.'''

from datetime import UTC, datetime
from time import perf_counter_ns
from typing import Any

import httpx

from app.models.enums import HealthCheckStatus
from monitor.contracts import HealthCheckResult, MonitoredIntegration


HTTP_ERROR_TYPES = {
    400: 'INVALID_PAYLOAD',
    401: 'AUTHENTICATION_ERROR',
    404: 'ENDPOINT_NOT_FOUND',
    500: 'INTERNAL_SERVER_ERROR',
    503: 'SERVICE_UNAVAILABLE',
}


class IntegrationChecker:
    '''Execute and classify one integration request at a time.'''

    def __init__(
        self,
        client: httpx.Client,
        *,
        timeout_seconds: float,
        latency_threshold_ms: int,
        expected_fields: dict[str, frozenset[str]],
    ) -> None:
        self._client = client
        self._timeout_seconds = timeout_seconds
        self._latency_threshold_ms = latency_threshold_ms
        self._expected_fields = expected_fields

    def check(
        self,
        integration: MonitoredIntegration,
    ) -> HealthCheckResult:
        '''Call an integration and return a result for every possible outcome.'''
        checked_at = datetime.now(UTC)
        started_at = perf_counter_ns()

        try:
            response = self._client.get(
                integration.url,
                timeout=self._timeout_seconds,
            )
            response_time_ms = self._elapsed_ms(started_at)
            return self._classify_response(
                integration,
                response,
                checked_at,
                response_time_ms,
            )
        except httpx.TimeoutException as exc:
            return self._failed_result(
                integration,
                checked_at,
                started_at,
                error_type='TIMEOUT',
                error_message=(
                    f'Request exceeded {self._timeout_seconds:g}s timeout '
                    f'({type(exc).__name__}).'
                ),
            )
        except httpx.ConnectError as exc:
            return self._failed_result(
                integration,
                checked_at,
                started_at,
                error_type='CONNECTION_ERROR',
                error_message=(
                    f'Could not connect to integration '
                    f'({type(exc).__name__}).'
                ),
            )
        except httpx.RequestError as exc:
            return self._failed_result(
                integration,
                checked_at,
                started_at,
                error_type='REQUEST_ERROR',
                error_message=(
                    f'HTTP request failed before a response was received '
                    f'({type(exc).__name__}).'
                ),
            )

    def _classify_response(
        self,
        integration: MonitoredIntegration,
        response: httpx.Response,
        checked_at: datetime,
        response_time_ms: int,
    ) -> HealthCheckResult:
        if not response.is_success:
            error_type = HTTP_ERROR_TYPES.get(
                response.status_code,
                'HTTP_ERROR',
            )
            return HealthCheckResult(
                integration_id=integration.id,
                integration_name=integration.name,
                endpoint=integration.endpoint,
                checked_at=checked_at,
                http_status=response.status_code,
                response_time_ms=response_time_ms,
                status=HealthCheckStatus.FAILED,
                error_type=error_type,
                error_message=(
                    f'HTTP {response.status_code} {response.reason_phrase}'
                ),
                payload_summary=self._summarize_response(response),
            )

        try:
            payload = response.json()
        except ValueError:
            return HealthCheckResult(
                integration_id=integration.id,
                integration_name=integration.name,
                endpoint=integration.endpoint,
                checked_at=checked_at,
                http_status=response.status_code,
                response_time_ms=response_time_ms,
                status=HealthCheckStatus.FAILED,
                error_type='INVALID_JSON',
                error_message='Response body is not valid JSON.',
                payload_summary={
                    'content_type': response.headers.get('content-type'),
                    'body_size_bytes': len(response.content),
                },
            )

        contract_error = self._validate_contract(integration, payload)
        if contract_error is not None:
            return HealthCheckResult(
                integration_id=integration.id,
                integration_name=integration.name,
                endpoint=integration.endpoint,
                checked_at=checked_at,
                http_status=response.status_code,
                response_time_ms=response_time_ms,
                status=HealthCheckStatus.FAILED,
                error_type='UNEXPECTED_PAYLOAD',
                error_message=contract_error,
                payload_summary=self._summarize_payload(payload),
            )

        if response_time_ms > self._latency_threshold_ms:
            return HealthCheckResult(
                integration_id=integration.id,
                integration_name=integration.name,
                endpoint=integration.endpoint,
                checked_at=checked_at,
                http_status=response.status_code,
                response_time_ms=response_time_ms,
                status=HealthCheckStatus.FAILED,
                error_type='HIGH_LATENCY',
                error_message=(
                    f'Response time {response_time_ms}ms exceeded '
                    f'{self._latency_threshold_ms}ms threshold.'
                ),
            )

        return HealthCheckResult(
            integration_id=integration.id,
            integration_name=integration.name,
            endpoint=integration.endpoint,
            checked_at=checked_at,
            http_status=response.status_code,
            response_time_ms=response_time_ms,
            status=HealthCheckStatus.SUCCESS,
        )

    def _validate_contract(
        self,
        integration: MonitoredIntegration,
        payload: Any,
    ) -> str | None:
        if not isinstance(payload, dict):
            return (
                f'Expected a JSON object, received '
                f'{type(payload).__name__}.'
            )

        required_fields = self._expected_fields.get(
            integration.name,
            frozenset(),
        )
        missing_fields = sorted(required_fields.difference(payload))
        if missing_fields:
            missing_field_names = ', '.join(missing_fields)
            return (
                'Response is missing required fields: '
                f'{missing_field_names}.'
            )
        return None

    @staticmethod
    def _summarize_response(
        response: httpx.Response,
    ) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError:
            return {
                'content_type': response.headers.get('content-type'),
                'body_size_bytes': len(response.content),
            }
        return IntegrationChecker._summarize_payload(payload)

    @staticmethod
    def _summarize_payload(payload: Any) -> dict[str, Any]:
        if isinstance(payload, dict):
            keys = sorted(str(key) for key in payload)[:20]
            return {
                'payload_type': 'object',
                'keys': keys,
                'field_count': len(payload),
            }
        if isinstance(payload, list):
            return {
                'payload_type': 'array',
                'item_count': len(payload),
            }
        return {'payload_type': type(payload).__name__}

    @staticmethod
    def _elapsed_ms(started_at: int) -> int:
        return max(0, round((perf_counter_ns() - started_at) / 1_000_000))

    def _failed_result(
        self,
        integration: MonitoredIntegration,
        checked_at: datetime,
        started_at: int,
        *,
        error_type: str,
        error_message: str,
    ) -> HealthCheckResult:
        return HealthCheckResult(
            integration_id=integration.id,
            integration_name=integration.name,
            endpoint=integration.endpoint,
            checked_at=checked_at,
            http_status=None,
            response_time_ms=self._elapsed_ms(started_at),
            status=HealthCheckStatus.FAILED,
            error_type=error_type,
            error_message=error_message,
        )
