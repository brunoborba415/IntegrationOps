'''Create the initial monitoring and incident schema.

Revision ID: 20260823_01
Revises:
Create Date: 2026-08-23
'''

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '20260823_01'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    '''Create integrations, health checks, incidents and incident events.'''
    op.create_table(
        'integrations',
        sa.Column(
            'id',
            sa.BigInteger(),
            sa.Identity(),
            nullable=False,
        ),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=False),
        sa.Column('endpoint', sa.String(length=500), nullable=False),
        sa.Column(
            'active',
            sa.Boolean(),
            server_default=sa.text('true'),
            nullable=False,
        ),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id', name='pk_integrations'),
        sa.UniqueConstraint('name', name='uq_integrations_name'),
    )
    op.create_index(
        'ix_integrations_active',
        'integrations',
        ['active'],
        unique=False,
    )

    op.create_table(
        'health_checks',
        sa.Column(
            'id',
            sa.BigInteger(),
            sa.Identity(),
            nullable=False,
        ),
        sa.Column('integration_id', sa.BigInteger(), nullable=False),
        sa.Column(
            'checked_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column('http_status', sa.SmallInteger(), nullable=True),
        sa.Column('response_time_ms', sa.Integer(), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'SUCCESS',
                'FAILED',
                name='health_check_status',
            ),
            nullable=False,
        ),
        sa.Column('error_type', sa.String(length=80), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column(
            'payload_summary',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.CheckConstraint(
            'http_status IS NULL OR http_status BETWEEN 100 AND 599',
            name='ck_health_checks_http_status_range',
        ),
        sa.CheckConstraint(
            'response_time_ms >= 0',
            name='ck_health_checks_response_time_non_negative',
        ),
        sa.ForeignKeyConstraint(
            ['integration_id'],
            ['integrations.id'],
            name='fk_health_checks_integration_id_integrations',
            ondelete='RESTRICT',
        ),
        sa.PrimaryKeyConstraint('id', name='pk_health_checks'),
    )
    op.create_index(
        'ix_health_checks_integration_checked_at',
        'health_checks',
        ['integration_id', 'checked_at'],
        unique=False,
    )
    op.create_index(
        'ix_health_checks_status_checked_at',
        'health_checks',
        ['status', 'checked_at'],
        unique=False,
    )

    op.create_table(
        'incidents',
        sa.Column(
            'id',
            sa.BigInteger(),
            sa.Identity(),
            nullable=False,
        ),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('integration_id', sa.BigInteger(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column(
            'severity',
            sa.Enum(
                'LOW',
                'MEDIUM',
                'HIGH',
                name='incident_severity',
            ),
            nullable=False,
        ),
        sa.Column(
            'status',
            sa.Enum(
                'OPEN',
                'RESOLVED',
                name='incident_status',
            ),
            server_default='OPEN',
            nullable=False,
        ),
        sa.Column(
            'opened_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'resolved_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column('root_cause', sa.Text(), nullable=True),
        sa.CheckConstraint(
            'resolved_at IS NULL OR resolved_at >= opened_at',
            name='ck_incidents_resolution_after_opening',
        ),
        sa.ForeignKeyConstraint(
            ['integration_id'],
            ['integrations.id'],
            name='fk_incidents_integration_id_integrations',
            ondelete='RESTRICT',
        ),
        sa.PrimaryKeyConstraint('id', name='pk_incidents'),
        sa.UniqueConstraint('code', name='uq_incidents_code'),
    )
    op.create_index(
        'ix_incidents_integration_status',
        'incidents',
        ['integration_id', 'status'],
        unique=False,
    )
    op.create_index(
        'ix_incidents_opened_at',
        'incidents',
        ['opened_at'],
        unique=False,
    )
    op.create_index(
        'ix_incidents_status_severity',
        'incidents',
        ['status', 'severity'],
        unique=False,
    )
    op.create_index(
        'uq_incidents_one_open_per_integration',
        'incidents',
        ['integration_id'],
        unique=True,
        postgresql_where=sa.text('status = \'OPEN\''),
    )

    op.create_table(
        'incident_events',
        sa.Column(
            'id',
            sa.BigInteger(),
            sa.Identity(),
            nullable=False,
        ),
        sa.Column('incident_id', sa.BigInteger(), nullable=False),
        sa.Column(
            'event_type',
            sa.Enum(
                'OPENED',
                'RECOVERY_DETECTED',
                'RESOLVED',
                'ROOT_CAUSE_UPDATED',
                name='incident_event_type',
            ),
            nullable=False,
        ),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['incident_id'],
            ['incidents.id'],
            name='fk_incident_events_incident_id_incidents',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name='pk_incident_events'),
    )
    op.create_index(
        'ix_incident_events_incident_created_at',
        'incident_events',
        ['incident_id', 'created_at'],
        unique=False,
    )


def downgrade() -> None:
    '''Remove the complete initial schema.'''
    op.drop_table('incident_events')
    op.drop_table('incidents')
    op.drop_table('health_checks')
    op.drop_table('integrations')

    op.execute('DROP TYPE incident_event_type')
    op.execute('DROP TYPE incident_status')
    op.execute('DROP TYPE incident_severity')
    op.execute('DROP TYPE health_check_status')
