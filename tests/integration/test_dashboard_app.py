'''Testes de integração do script Streamlit com o cliente da API.'''

from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from app.core.config import settings
from dashboard.api_client import (
    DashboardApiError,
    DashboardData,
    IntegrationOpsApiClient,
)


DASHBOARD_FILE = Path(__file__).resolve().parents[2] / 'dashboard' / 'app.py'


@pytest.mark.integration
def test_dashboard_renders_operational_snapshot(
    dashboard_data: DashboardData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        settings,
        'dashboard_api_url',
        'http://dashboard-success.test',
    )
    with patch.object(
        IntegrationOpsApiClient,
        'load_dashboard_data',
        return_value=dashboard_data,
    ):
        dashboard = AppTest.from_file(str(DASHBOARD_FILE)).run(timeout=20)

    assert not dashboard.exception
    assert dashboard.title[0].value == 'IntegrationOps'
    assert [metric.label for metric in dashboard.metric] == [
        'Disponibilidade do sistema',
        'Incidentes abertos',
        'MTTR',
        'Tempo médio de resposta',
    ]
    assert dashboard.metric[0].value == '75.00%'
    assert dashboard.metric[1].value == '1'
    assert len(dashboard.dataframe) == 3


@pytest.mark.integration
def test_dashboard_explains_api_connection_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        settings,
        'dashboard_api_url',
        'http://dashboard-failure.test',
    )
    with patch.object(
        IntegrationOpsApiClient,
        'load_dashboard_data',
        side_effect=DashboardApiError('API indisponível para o teste.'),
    ):
        dashboard = AppTest.from_file(str(DASHBOARD_FILE)).run(timeout=20)

    assert not dashboard.exception
    assert dashboard.error[0].value == 'API indisponível para o teste.'
    assert 'uvicorn app.main:app' in dashboard.info[0].value
