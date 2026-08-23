'''Operações de persistência das verificações de saúde.'''

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import HealthCheckStatus
from app.models.health_check import HealthCheck
from app.models.integration import Integration


class HealthCheckRepository:
    '''Armazena resultados imutáveis de monitoramento.'''

    def add(
        self,
        session: Session,
        health_check: HealthCheck,
    ) -> HealthCheck:
        '''Adiciona um resultado à transação atual.'''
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
        '''Retorna as verificações recentes em ordem decrescente estável.'''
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

    def list_paginated(
        self,
        session: Session,
        *,
        integration_name: str | None,
        check_status: HealthCheckStatus | None,
        checked_from: datetime | None,
        checked_to: datetime | None,
        limit: int,
        offset: int,
    ) -> tuple[Sequence[HealthCheck], int]:
        '''Retorna verificações filtradas em ordem cronológica inversa.'''
        filters = []
        if integration_name:
            filters.append(
                Integration.name.icontains(
                    integration_name.strip(),
                    autoescape=True,
                ),
            )
        if check_status is not None:
            filters.append(HealthCheck.status == check_status)
        if checked_from is not None:
            filters.append(HealthCheck.checked_at >= checked_from)
        if checked_to is not None:
            filters.append(HealthCheck.checked_at <= checked_to)

        base_query = (
            select(HealthCheck)
            .join(HealthCheck.integration)
            .where(*filters)
        )
        total = session.scalar(
            select(func.count())
            .select_from(HealthCheck)
            .join(HealthCheck.integration)
            .where(*filters),
        )
        statement = (
            base_query
            .options(selectinload(HealthCheck.integration))
            .order_by(
                HealthCheck.checked_at.desc(),
                HealthCheck.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return session.scalars(statement).all(), int(total or 0)
