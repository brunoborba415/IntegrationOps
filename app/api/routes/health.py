'''Application readiness endpoint.'''

from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import text

from app.api.dependencies import SessionDependency
from app.core.config import settings
from app.schemas.health import HealthResponse


router = APIRouter(tags=['Health'])


@router.get(
    '/health',
    response_model=HealthResponse,
    summary='Check API and database readiness',
)
def get_health(session: SessionDependency) -> HealthResponse:
    '''Return healthy only after PostgreSQL responds to a probe.'''
    session.execute(text('SELECT 1'))
    return HealthResponse(
        status='healthy',
        application=settings.app_name,
        environment=settings.app_environment,
        database='connected',
        timestamp=datetime.now(UTC),
    )

