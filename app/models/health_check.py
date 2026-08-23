'''Model de execução da verificação de saúde.'''

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import HealthCheckStatus

if TYPE_CHECKING:
    from app.models.integration import Integration


class HealthCheck(Base):
    '''Resultado e contexto de troubleshooting de uma execução do monitor.'''

    __tablename__ = 'health_checks'
    __table_args__ = (
        CheckConstraint(
            'response_time_ms >= 0',
            name='ck_health_checks_response_time_non_negative',
        ),
        CheckConstraint(
            'http_status IS NULL OR http_status BETWEEN 100 AND 599',
            name='ck_health_checks_http_status_range',
        ),
        Index(
            'ix_health_checks_integration_checked_at',
            'integration_id',
            'checked_at',
        ),
        Index(
            'ix_health_checks_status_checked_at',
            'status',
            'checked_at',
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        primary_key=True,
    )
    integration_id: Mapped[int] = mapped_column(
        ForeignKey('integrations.id', ondelete='RESTRICT'),
        nullable=False,
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    http_status: Mapped[int | None] = mapped_column(SmallInteger)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[HealthCheckStatus] = mapped_column(
        Enum(
            HealthCheckStatus,
            name='health_check_status',
            validate_strings=True,
        ),
        nullable=False,
    )
    error_type: Mapped[str | None] = mapped_column(String(80))
    error_message: Mapped[str | None] = mapped_column(Text)
    payload_summary: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB, 'postgresql'),
    )

    integration: Mapped[Integration] = relationship(
        back_populates='health_checks',
    )
