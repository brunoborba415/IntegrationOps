'''Model da linha do tempo de auditoria do incidente.'''

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import IncidentEventType

if TYPE_CHECKING:
    from app.models.incident import Incident


class IncidentEvent(Base):
    '''Registro imutável da linha do tempo associado a um incidente.'''

    __tablename__ = 'incident_events'
    __table_args__ = (
        Index(
            'ix_incident_events_incident_created_at',
            'incident_id',
            'created_at',
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )
    incident_id: Mapped[int] = mapped_column(
        ForeignKey('incidents.id', ondelete='CASCADE'),
        nullable=False,
    )
    event_type: Mapped[IncidentEventType] = mapped_column(
        Enum(
            IncidentEventType,
            name='incident_event_type',
            validate_strings=True,
        ),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    incident: Mapped[Incident] = relationship(back_populates='events')
