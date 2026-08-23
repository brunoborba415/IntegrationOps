'''Dashboard operacional do IntegrationOps em Streamlit.'''

import sys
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
from dashboard.api_client import (
    DashboardApiError,
    DashboardData,
    IntegrationOpsApiClient,
)
from dashboard.presentation import (
    build_history_rows,
    build_incident_rows,
    build_status_rows,
    format_milliseconds,
    format_mttr,
    format_percentage,
    format_timestamp,
)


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
    st.stop()

st.caption(
    'Indicadores calculados em '
    f'{format_timestamp(data.metrics.generated_at)}',
)
render_dashboard(data)
