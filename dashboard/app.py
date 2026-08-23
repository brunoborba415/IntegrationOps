'''Dashboard operacional do IntegrationOps em Streamlit.'''

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT_PATH = str(PROJECT_ROOT)
# O Streamlit prioriza a pasta dashboard; o pacote raiz app deve vir antes.
if PROJECT_ROOT_PATH in sys.path:
    sys.path.remove(PROJECT_ROOT_PATH)
sys.path.insert(0, PROJECT_ROOT_PATH)

import pandas as pd
import streamlit as st

from app.core.config import settings
from app.models.enums import HealthCheckStatus, IncidentSeverity
from app.schemas.health_check import HealthCheckResponse
from app.schemas.integration import IntegrationResponse
from dashboard.api_client import (
    DashboardApiError,
    DashboardData,
    IntegrationOpsApiClient,
)


STATUS_LABELS = {
    HealthCheckStatus.SUCCESS: 'Saudável',
    HealthCheckStatus.FAILED: 'Falha',
}
SEVERITY_LABELS = {
    IncidentSeverity.LOW: 'Baixa',
    IncidentSeverity.MEDIUM: 'Média',
    IncidentSeverity.HIGH: 'Alta',
}


@st.cache_data(ttl=15, show_spinner=False)
def load_dashboard_data(api_url: str) -> DashboardData:
    '''Consulta a API e mantém um cache curto para reduzir requisições.'''
    with IntegrationOpsApiClient(api_url) as client:
        return client.load_dashboard_data()


def apply_styles() -> None:
    '''Carrega os estilos visuais mantidos junto ao dashboard.'''
    stylesheet = Path(__file__).with_name('styles.css').read_text(
        encoding='utf-8',
    )
    st.markdown(f'<style>{stylesheet}</style>', unsafe_allow_html=True)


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


def render_cards(data: DashboardData) -> None:
    '''Exibe os quatro indicadores principais.'''
    system = data.metrics.system
    availability, incidents, mttr, response_time = st.columns(4)
    availability.metric(
        'Disponibilidade do sistema',
        format_percentage(system.availability_percentage),
    )
    incidents.metric('Incidentes abertos', system.incidents.open)
    mttr.metric('MTTR', format_mttr(system.mttr_minutes))
    response_time.metric(
        'Tempo médio de resposta',
        format_milliseconds(system.average_response_time_ms),
    )


def render_charts(data: DashboardData) -> None:
    '''Exibe incidentes e disponibilidade por integração.'''
    incidents_column, availability_column = st.columns(2)
    metrics = data.metrics.integrations

    with incidents_column:
        st.subheader('Incidentes por integração')
        incident_frame = pd.DataFrame(
            {
                'Integração': [item.integration_name for item in metrics],
                'Incidentes': [item.incidents.total for item in metrics],
            },
        )
        if incident_frame.empty:
            st.info('Ainda não existem integrações para exibir.')
        else:
            st.bar_chart(
                incident_frame,
                x='Integração',
                y='Incidentes',
                color='#315B7D',
                horizontal=True,
                height=300,
            )

    with availability_column:
        st.subheader('Disponibilidade por integração')
        availability_frame = pd.DataFrame(
            [
                {
                    'Integração': item.integration_name,
                    'Disponibilidade (%)': item.availability_percentage,
                }
                for item in metrics
                if item.availability_percentage is not None
            ],
        )
        if availability_frame.empty:
            st.info('Ainda não existem verificações para exibir.')
        else:
            st.bar_chart(
                availability_frame,
                x='Integração',
                y='Disponibilidade (%)',
                color='#4F6D7A',
                height=300,
            )


def render_dashboard(data: DashboardData) -> None:
    '''Renderiza todas as seções do painel.'''
    render_cards(data)

    st.subheader('Status das integrações')
    status_rows = build_status_rows(data)
    if status_rows:
        st.dataframe(
            pd.DataFrame(status_rows),
            hide_index=True,
            width='stretch',
        )
    else:
        st.info('Nenhuma integração ativa configurada.')

    st.subheader('Incidentes ativos')
    incident_rows = build_incident_rows(data)
    if incident_rows:
        st.dataframe(
            pd.DataFrame(incident_rows),
            hide_index=True,
            width='stretch',
        )
    else:
        st.info('Nenhum incidente ativo no momento.')

    render_charts(data)

    st.subheader('Histórico recente')
    history_rows = build_history_rows(data)
    if history_rows:
        st.dataframe(
            pd.DataFrame(history_rows),
            hide_index=True,
            width='stretch',
        )
    else:
        st.info('Nenhuma verificação foi executada até o momento.')


def main() -> None:
    '''Configura e executa o dashboard Streamlit.'''
    st.set_page_config(
        page_title='IntegrationOps | Operações',
        page_icon=':material/monitoring:',
        layout='wide',
    )
    apply_styles()

    st.title('IntegrationOps')
    st.caption('Monitoramento de APIs e Gestão de Incidentes')

    with st.sidebar:
        st.header('Controles')
        if st.button('Atualizar agora', width='stretch'):
            load_dashboard_data.clear()
            st.rerun()
        st.caption('Atualização automática do cache: 15 segundos')
        st.caption(f'API: {settings.dashboard_api_url}')

    try:
        with st.spinner('Carregando dados operacionais...'):
            data = load_dashboard_data(settings.dashboard_api_url)
    except DashboardApiError as exc:
        st.error(str(exc))
        st.info(
            'Inicie a API com: '
            '`python -m uvicorn app.main:app --reload`',
        )
        return

    st.caption(
        'Indicadores calculados em '
        f'{format_timestamp(data.metrics.generated_at)}',
    )
    render_dashboard(data)


if __name__ == '__main__':
    main()
