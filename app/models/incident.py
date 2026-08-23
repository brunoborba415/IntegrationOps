'''Model do ciclo de vida do incidente.'''

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import IncidentSeverity, IncidentStatus

if TYPE_CHECKING:
    from app.models.incident_event import IncidentEvent
    from app.models.integration import Integration


class Incident(Base):
    '''Incidente operacional aberto para uma integração monitorada.'''

    __tablename__ = 'incidents'
    __table_args__ = (
        CheckConstraint(
            'resolved_at IS NULL OR resolved_at >= opened_at',
            name='ck_incidents_resolution_after_opening',
        ),
        Index(
            'ix_incidents_status_severity',
            'status',
            'severity',
        ),
        Index(
            'ix_incidents_integration_status',
            'integration_id',
            'status',
        ),
        Index(
            'uq_incidents_one_open_per_integration',
            'integration_id',
            unique=True,
            postgresql_where=text('status = \'OPEN\''),
        ),
        Index('ix_incidents_opened_at', 'opened_at'),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )
    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
    )
    integration_id: Mapped[int] = mapped_column(
        ForeignKey('integrations.id', ondelete='RESTRICT'),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[IncidentSeverity] = mapped_column(
        Enum(
            IncidentSeverity,
            name='incident_severity',
            validate_strings=True,
        ),
        nullable=False,
    )
    status: Mapped[IncidentStatus] = mapped_column(
        Enum(
            IncidentStatus,
            name='incident_status',
            validate_strings=True,
        ),
        nullable=False,
        default=IncidentStatus.OPEN,
        server_default=IncidentStatus.OPEN.value,
    )
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    root_cause: Mapped[str | None] = mapped_column(Text)

    integration: Mapped[Integration] = relationship(
        back_populates='incidents',
    )
    events: Mapped[list[IncidentEvent]] = relationship(
        back_populates='incident',
        cascade='all, delete-orphan',
        passive_deletes=True,
        order_by='IncidentEvent.created_at',
    )
