'''Model de configuração da integração.'''

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, Identity, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.health_check import HealthCheck
    from app.models.incident import Incident


class Integration(Base):
    '''Endpoint de API externa monitorado pelo IntegrationOps.'''

    __tablename__ = 'integrations'

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text('true'),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    health_checks: Mapped[list[HealthCheck]] = relationship(
        back_populates='integration',
        passive_deletes=True,
    )
    incidents: Mapped[list[Incident]] = relationship(
        back_populates='integration',
        passive_deletes=True,
    )
