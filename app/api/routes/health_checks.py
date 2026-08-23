'''Health-check history query endpoints.'''

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import SessionDependency
from app.models.enums import HealthCheckStatus
from app.repositories.health_check import HealthCheckRepository
from app.schemas.common import Page
from app.schemas.health_check import HealthCheckResponse


router = APIRouter(prefix='/health-checks', tags=['Health Checks'])
repository = HealthCheckRepository()


@router.get(
    '',
    response_model=Page[HealthCheckResponse],
    summary='List integration health-check history',
)
def list_health_checks(
    session: SessionDependency,
    integration: Annotated[
        str | None,
        Query(min_length=1, max_length=120, pattern=r'.*\S.*'),
    ] = None,
    check_status: Annotated[
        HealthCheckStatus | None,
        Query(alias='status'),
    ] = None,
    checked_from: datetime | None = None,
    checked_to: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[HealthCheckResponse]:
    '''Return newest checks with integration, status and time filters.'''
    if (
        checked_from is not None
        and checked_to is not None
        and checked_from > checked_to
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail='checked_from must be earlier than or equal to checked_to.',
        )

    health_checks, total = repository.list_paginated(
        session,
        integration_name=integration,
        check_status=check_status,
        checked_from=checked_from,
        checked_to=checked_to,
        limit=limit,
        offset=offset,
    )
    return Page[HealthCheckResponse](
        items=[
            HealthCheckResponse.model_validate(health_check)
            for health_check in health_checks
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
