'''Endpoint de disponibilidade da aplicação.'''

from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import text

from app.api.dependencies import SessionDependency
from app.core.config import settings
from app.schemas.health import HealthResponse


router = APIRouter(tags=['Saúde'])


@router.get(
    '/health',
    response_model=HealthResponse,
    summary='Verificar disponibilidade da API e do banco de dados',
)
def get_health(session: SessionDependency) -> HealthResponse:
    '''Retorna saudável somente após o PostgreSQL responder à verificação.'''
    session.execute(text('SELECT 1'))
    return HealthResponse(
        status='healthy',
        application=settings.app_name,
        environment=settings.app_environment,
        database='connected',
        timestamp=datetime.now(UTC),
    )
