'''Add the incident code sequence.

Revision ID: 20260823_02
Revises: 20260823_01
Create Date: 2026-08-23
'''

from collections.abc import Sequence

from alembic import op


revision: str = '20260823_02'
down_revision: str | None = '20260823_01'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    '''Create a concurrency-safe source for INC codes.'''
    op.execute('CREATE SEQUENCE incident_code_seq START WITH 1 INCREMENT BY 1')


def downgrade() -> None:
    '''Remove the incident code sequence.'''
    op.execute('DROP SEQUENCE incident_code_seq')

