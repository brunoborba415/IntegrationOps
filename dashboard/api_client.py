'''Cliente HTTP tipado utilizado pelo dashboard Streamlit.'''

from dataclasses import dataclass
from types import TracebackType

import httpx
from pydantic import ValidationError

from app.schemas.common import Page
from app.schemas.health_check import HealthCheckResponse
from app.schemas.incident import IncidentResponse
from app.schemas.integration import IntegrationResponse
from app.schemas.metrics import MetricsResponse


class DashboardApiError(RuntimeError):
    '''Falha tratada ao consultar ou validar dados da API principal.'''


@dataclass(frozen=True, slots=True)
class DashboardData:
    '''Dados necessários para renderizar uma atualização do dashboard.'''

    metrics: MetricsResponse
    integrations: tuple[IntegrationResponse, ...]
    health_checks: tuple[HealthCheckResponse, ...]
    open_incidents: tuple[IncidentResponse, ...]


class IntegrationOpsApiClient:
    '''Consulta endpoints de leitura da API principal.'''

    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float = 10.0,
    ) -> None:
        try:
            self._client = httpx.Client(
                base_url=base_url.rstrip('/'),
                timeout=timeout_seconds,
                headers={'User-Agent': 'IntegrationOps-Dashboard/0.1'},
            )
        except (httpx.InvalidURL, ValueError) as exc:
            raise DashboardApiError(
                'A URL configurada para a API principal é inválida.',
            ) from exc

    def __enter__(self) -> 'IntegrationOpsApiClient':
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.close()

    def load_dashboard_data(self) -> DashboardData:
        '''Carrega os recursos usados por uma renderização.'''
        metrics = MetricsResponse.model_validate(self._get('/metrics'))
        integrations = Page[IntegrationResponse].model_validate(
            self._get(
                '/integrations',
                params={'active': 'true', 'limit': 100},
            ),
        )
        health_checks = Page[HealthCheckResponse].model_validate(
            self._get('/health-checks', params={'limit': 100}),
        )
        incidents = Page[IncidentResponse].model_validate(
            self._get(
                '/incidents',
                params={'status': 'OPEN', 'limit': 100},
            ),
        )
        return DashboardData(
            metrics=metrics,
            integrations=tuple(integrations.items),
            health_checks=tuple(health_checks.items),
            open_incidents=tuple(incidents.items),
        )

    def _get(
        self,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
    ) -> object:
        try:
            response = self._client.get(path, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException as exc:
            raise DashboardApiError(
                f'Tempo limite excedido ao consultar {path}.',
            ) from exc
        except httpx.ConnectError as exc:
            raise DashboardApiError(
                'Não foi possível conectar à API principal. '
                'Confirme se o FastAPI está em execução.',
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise DashboardApiError(
                f'A API retornou HTTP {exc.response.status_code} em {path}.',
            ) from exc
        except (ValueError, ValidationError) as exc:
            raise DashboardApiError(
                f'A API retornou dados inválidos em {path}.',
            ) from exc
        except httpx.RequestError as exc:
            raise DashboardApiError(
                f'Falha de comunicação com a API em {path}.',
            ) from exc
