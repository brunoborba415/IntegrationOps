'''Persistence operations for monitored integrations.'''

from collections.abc import Sequence

from sqlalchemy import select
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
