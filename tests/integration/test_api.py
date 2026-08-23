'''Testes de integração das rotas FastAPI e seus contratos.'''

from collections.abc import Iterator
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_database_session
from app.api.routes import incidents, metrics
from app.main import app
from dashboard.api_client import DashboardData


class FakeSession:
    def __init__(self) -> None:
        self.executed_statements: list[object] = []

    def execute(self, statement: object) -> None:
        self.executed_statements.append(statement)


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


@pytest.fixture
def api_client(fake_session: FakeSession) -> Iterator[TestClient]:
    def override_database_session() -> Iterator[FakeSession]:
        yield fake_session

    app.dependency_overrides[get_database_session] = override_database_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.integration
def test_health_endpoint_checks_database(
    api_client: TestClient,
    fake_session: FakeSession,
) -> None:
    response = api_client.get('/health')

    assert response.status_code == 200
    assert response.json()['status'] == 'healthy'
    assert response.json()['database'] == 'connected'
    assert len(fake_session.executed_statements) == 1


@pytest.mark.integration
def test_metrics_endpoint_returns_service_contract(
    api_client: TestClient,
    dashboard_data: DashboardData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def calculate(session: object) -> object:
        return dashboard_data.metrics

    monkeypatch.setattr(metrics.service, 'calculate', calculate)

    response = api_client.get('/metrics')

    assert response.status_code == 200
    payload = response.json()
    assert payload['system']['availability_percentage'] == 75.0
    assert payload['system']['mttr_minutes'] == 30.0
    assert len(payload['integrations']) == 2


@pytest.mark.integration
def test_incident_detail_returns_portuguese_not_found(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        incidents.repository,
        'get_by_id_with_details',
        lambda session, incident_id: None,
    )

    response = api_client.get('/incidents/999')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Incidente 999 não encontrado.'}


@pytest.mark.integration
def test_health_checks_rejects_inverted_date_range(
    api_client: TestClient,
) -> None:
    response = api_client.get(
        '/health-checks',
        params={
            'checked_from': '2026-08-24T00:00:00Z',
            'checked_to': '2026-08-23T00:00:00Z',
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        'detail': 'checked_from deve ser anterior ou igual a checked_to.',
    }
