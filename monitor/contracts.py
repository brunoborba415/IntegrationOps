'''Typed values passed between monitoring and persistence components.'''

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.models.enums import HealthCheckStatus
from app.models.health_check import HealthCheck
from app.models.integration import Integration


@dataclass(frozen=True, slots=True)
class MonitoredIntegration:
    '''Detached integration data required by the HTTP checker.'''

    id: int
    name: str
    base_url: str
    endpoint: str

    @classmethod
    def from_model(cls, integration: Integration) -> 'MonitoredIntegration':
        '''Copy loaded ORM values before the database session closes.'''
        return cls(
            id=integration.id,
            name=integration.name,
            base_url=integration.base_url,
            endpoint=integration.endpoint,
        )

    @property
    def url(self) -> str:
        '''Build the monitored URL without duplicating path separators.'''
        base_url = self.base_url.rstrip('/')
        endpoint = self.endpoint.lstrip('/')
        return f'{base_url}/{endpoint}'


@dataclass(frozen=True, slots=True)
class HealthCheckResult:
    '''Complete outcome of one HTTP monitoring execution.'''

    integration_id: int
    integration_name: str
    endpoint: str
    checked_at: datetime
    http_status: int | None
    response_time_ms: int
    status: HealthCheckStatus
    error_type: str | None = None
    error_message: str | None = None
    payload_summary: dict[str, Any] | None = None

    def to_model(self) -> HealthCheck:
        '''Create the persistence model for this result.'''
        return HealthCheck(
            integration_id=self.integration_id,
            checked_at=self.checked_at,
            http_status=self.http_status,
            response_time_ms=self.response_time_ms,
            status=self.status,
            error_type=self.error_type,
            error_message=self.error_message,
            payload_summary=self.payload_summary,
        )
