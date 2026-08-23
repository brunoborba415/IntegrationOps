'''Transformações puras utilizadas pela apresentação do dashboard.'''

from datetime import UTC, datetime, timedelta

from app.models.enums import HealthCheckStatus, IncidentSeverity
from app.schemas.health_check import HealthCheckResponse
from app.schemas.integration import IntegrationResponse
from dashboard.api_client import DashboardData


STATUS_LABELS = {
    HealthCheckStatus.SUCCESS: 'Saudável',
    HealthCheckStatus.FAILED: 'Falha',
}
SEVERITY_LABELS = {
    IncidentSeverity.LOW: 'Baixa',
    IncidentSeverity.MEDIUM: 'Média',
    IncidentSeverity.HIGH: 'Alta',
}


def format_percentage(value: float | None) -> str:
    '''Formata percentuais ou informa ausência de dados.'''
    return f'{value:.2f}%' if value is not None else 'N/D'


def format_milliseconds(value: float | None) -> str:
    '''Formata uma latência em milissegundos.'''
    return f'{value:.2f} ms' if value is not None else 'N/D'


def format_mttr(value: float | None) -> str:
    '''Formata o MTTR em minutos.'''
    return f'{value:.2f} min' if value is not None else 'N/D'


def format_timestamp(value: datetime | None) -> str:
    '''Formata um timestamp com indicação explícita de UTC.'''
    if value is None:
        return 'Sem dados'
    return value.astimezone(UTC).strftime('%d/%m/%Y %H:%M:%S UTC')


def format_duration(opened_at: datetime, now: datetime | None = None) -> str:
    '''Formata a duração de um incidente de maneira compacta.'''
    reference = now or datetime.now(UTC)
    duration = max(reference - opened_at, timedelta())
    days = duration.days
    hours, remainder = divmod(duration.seconds, 3_600)
    minutes = remainder // 60
    if days:
        return f'{days}d {hours}h'
    if hours:
        return f'{hours}h {minutes}min'
    return f'{minutes}min'


def latest_checks_by_integration(
    health_checks: tuple[HealthCheckResponse, ...],
) -> dict[int, HealthCheckResponse]:
    '''Seleciona a verificação mais recente de cada integração.'''
    latest: dict[int, HealthCheckResponse] = {}
    for health_check in health_checks:
        latest.setdefault(health_check.integration_id, health_check)
    return latest


def build_status_rows(data: DashboardData) -> list[dict[str, object]]:
    '''Monta as linhas da tabela de status das integrações.'''
    latest = latest_checks_by_integration(data.health_checks)
    incident_integration_ids = {
        incident.integration_id for incident in data.open_incidents
    }
    rows = []
    for integration in data.integrations:
        health_check = latest.get(integration.id)
        status_label = _integration_status(
            integration,
            health_check,
            incident_integration_ids,
        )
        rows.append(
            {
                'Integração': integration.name,
                'Status': status_label,
                'Última verificação': format_timestamp(
                    health_check.checked_at if health_check else None,
                ),
                'Latência': (
                    f'{health_check.response_time_ms} ms'
                    if health_check is not None
                    else 'Sem dados'
                ),
            },
        )
    return rows


def _integration_status(
    integration: IntegrationResponse,
    health_check: HealthCheckResponse | None,
    incident_integration_ids: set[int],
) -> str:
    if health_check is None:
        return 'Sem dados'
    if health_check.status is HealthCheckStatus.FAILED:
        return STATUS_LABELS[HealthCheckStatus.FAILED]
    if integration.id in incident_integration_ids:
        return 'Em recuperação'
    return STATUS_LABELS[HealthCheckStatus.SUCCESS]


def build_incident_rows(data: DashboardData) -> list[dict[str, object]]:
    '''Monta as linhas de incidentes ativos.'''
    now = datetime.now(UTC)
    return [
        {
            'Incidente': incident.code,
            'Integração': incident.integration.name,
            'Severidade': SEVERITY_LABELS[incident.severity],
            'Aberto em': format_timestamp(incident.opened_at),
            'Duração': format_duration(incident.opened_at, now),
        }
        for incident in data.open_incidents
    ]


def build_history_rows(data: DashboardData) -> list[dict[str, object]]:
    '''Monta as vinte verificações mais recentes.'''
    return [
        {
            'Integração': health_check.integration.name,
            'Verificado em': format_timestamp(health_check.checked_at),
            'HTTP': health_check.http_status or '-',
            'Latência': f'{health_check.response_time_ms} ms',
            'Status': (
                'Sucesso'
                if health_check.status is HealthCheckStatus.SUCCESS
                else 'Falha'
            ),
            'Erro': health_check.error_message or '-',
        }
        for health_check in data.health_checks[:20]
    ]
