'''Persistence operations for health-check executions.'''

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.health_check import HealthCheck


class HealthCheckRepository:
    '''Store immutable monitoring results.'''

    def add(
        self,
        session: Session,
        health_check: HealthCheck,
    ) -> HealthCheck:
        '''Add one result to the current transaction.'''
        session.add(health_check)
        session.flush()
        return health_check

    def get_latest_for_integration(
        self,
        session: Session,
        integration_id: int,
        *,
        limit: int,
    ) -> Sequence[HealthCheck]:
        '''Return the newest checks in deterministic descending order.'''
        statement = (
            select(HealthCheck)
            .where(HealthCheck.integration_id == integration_id)
            .order_by(
                HealthCheck.checked_at.desc(),
                HealthCheck.id.desc(),
            )
            .limit(limit)
        )
        return session.scalars(statement).all()
