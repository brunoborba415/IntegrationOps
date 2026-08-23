'''Contratos de resposta das métricas operacionais.'''

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class IncidentCountMetrics(BaseModel):
    '''Contagem de incidentes por estado do ciclo de vida.'''

    total: int = Field(ge=0)
    open: int = Field(ge=0)
    resolved: int = Field(ge=0)


class LatencyMetrics(BaseModel):
    '''Estatísticas de latência em milissegundos.'''

    average_ms: float | None = Field(default=None, ge=0)
    minimum_ms: int | None = Field(default=None, ge=0)
    maximum_ms: int | None = Field(default=None, ge=0)


class SystemMetrics(BaseModel):
    '''Indicadores consolidados utilizados nos cards do dashboard.'''

    total_health_checks: int = Field(ge=0)
    successful_health_checks: int = Field(ge=0)
    availability_percentage: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )
    average_response_time_ms: float | None = Field(default=None, ge=0)
    mttr_minutes: float | None = Field(default=None, ge=0)
    incidents: IncidentCountMetrics


class IntegrationMetrics(BaseModel):
    '''Disponibilidade, latência e incidentes de uma integração.'''

    integration_id: int
    integration_name: str
    active: bool
    total_health_checks: int = Field(ge=0)
    successful_health_checks: int = Field(ge=0)
    availability_percentage: float | None = Field(
        default=None,
        ge=0,
        le=100,
    )
    latency: LatencyMetrics
    incidents: IncidentCountMetrics


class MetricsResponse(BaseModel):
    '''Snapshot das métricas calculadas sobre todo o histórico.'''

    generated_at: datetime
    scope: Literal['all_time'] = 'all_time'
    system: SystemMetrics
    integrations: list[IntegrationMetrics]

