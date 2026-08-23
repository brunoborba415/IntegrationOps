'''Regras centralizadas e substituíveis de severidade dos incidentes.'''

from collections.abc import Sequence
from types import MappingProxyType

from app.models.enums import IncidentSeverity
from app.models.health_check import HealthCheck


SEVERITY_BY_ERROR_TYPE = MappingProxyType(
    {
        'HIGH_LATENCY': IncidentSeverity.LOW,
        'INVALID_PAYLOAD': IncidentSeverity.MEDIUM,
        'INVALID_JSON': IncidentSeverity.MEDIUM,
        'UNEXPECTED_PAYLOAD': IncidentSeverity.MEDIUM,
        'ENDPOINT_NOT_FOUND': IncidentSeverity.MEDIUM,
        'HTTP_ERROR': IncidentSeverity.MEDIUM,
        'AUTHENTICATION_ERROR': IncidentSeverity.HIGH,
        'INTERNAL_SERVER_ERROR': IncidentSeverity.HIGH,
        'SERVICE_UNAVAILABLE': IncidentSeverity.HIGH,
        'TIMEOUT': IncidentSeverity.HIGH,
        'CONNECTION_ERROR': IncidentSeverity.HIGH,
        'REQUEST_ERROR': IncidentSeverity.HIGH,
    },
)

SEVERITY_RANK = {
    IncidentSeverity.LOW: 1,
    IncidentSeverity.MEDIUM: 2,
    IncidentSeverity.HIGH: 3,
}


def severity_for_error_type(error_type: str | None) -> IncidentSeverity:
    '''Mapeia um erro normalizado para sua severidade de incidente.'''
    if error_type is None:
        return IncidentSeverity.MEDIUM
    return SEVERITY_BY_ERROR_TYPE.get(
        error_type,
        IncidentSeverity.MEDIUM,
    )


def highest_severity(
    health_checks: Sequence[HealthCheck],
) -> IncidentSeverity:
    '''Usa o maior impacto encontrado na janela de falhas que originou o caso.'''
    severities = (
        severity_for_error_type(health_check.error_type)
        for health_check in health_checks
    )
    return max(
        severities,
        key=SEVERITY_RANK.__getitem__,
        default=IncidentSeverity.MEDIUM,
    )
