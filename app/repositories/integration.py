'''Persistence operations for monitored integrations.'''

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.integration import Integration


class IntegrationRepository:
    '''Read and synchronize integration configuration.'''

    def list_active(self, session: Session) -> Sequence[Integration]:
        '''Return active integrations in stable name order.'''
        statement = (
            select(Integration)
            .where(Integration.active.is_(True))
            .order_by(Integration.name)
        )
        return session.scalars(statement).all()

    def list_paginated(
        self,
        session: Session,
        *,
        active: bool | None,
        limit: int,
        offset: int,
    ) -> tuple[Sequence[Integration], int]:
        '''Return a filtered page and its total number of integrations.'''
        filters = []
        if active is not None:
            filters.append(Integration.active.is_(active))

        total = session.scalar(
            select(func.count())
            .select_from(Integration)
            .where(*filters),
        )
        statement = (
            select(Integration)
            .where(*filters)
            .order_by(Integration.name, Integration.id)
            .limit(limit)
            .offset(offset)
        )
        return session.scalars(statement).all(), int(total or 0)

    def get_for_update(
        self,
        session: Session,
        integration_id: int,
    ) -> Integration | None:
        '''Lock one integration while evaluating incident rules.'''
        statement = (
            select(Integration)
            .where(Integration.id == integration_id)
            .with_for_update()
        )
        return session.scalar(statement)

    def upsert(
        self,
        session: Session,
        *,
        name: str,
        base_url: str,
        endpoint: str,
        active: bool = True,
    ) -> Integration:
        '''Create or update one integration by its unique name.'''
        integration = session.scalar(
            select(Integration).where(Integration.name == name),
        )
        if integration is None:
            integration = Integration(
                name=name,
                base_url=base_url,
                endpoint=endpoint,
                active=active,
            )
            session.add(integration)
        else:
            integration.base_url = base_url
            integration.endpoint = endpoint
            integration.active = active
        session.flush()
        return integration
