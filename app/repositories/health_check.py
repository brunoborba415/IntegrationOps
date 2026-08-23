'''Persistence operations for health-check executions.'''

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

