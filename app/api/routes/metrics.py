'''Endpoint de consulta das métricas operacionais.'''

from fastapi import APIRouter

from app.api.dependencies import SessionDependency
from app.schemas.metrics import MetricsResponse
from app.services.metrics import MetricsService


router = APIRouter(tags=['Métricas'])
service = MetricsService()


@router.get(
    '/metrics',
    response_model=MetricsResponse,
    summary='Consultar métricas operacionais consolidadas',
)
def get_metrics(session: SessionDependency) -> MetricsResponse:
    '''Retorna disponibilidade, MTTR, incidentes e latência.'''
    return service.calculate(session)

