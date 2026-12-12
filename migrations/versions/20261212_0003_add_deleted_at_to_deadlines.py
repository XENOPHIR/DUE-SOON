"""Add deleted_at to deadlines: deleted deadlines stay in the database.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-12 15:47:24.591686
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("deadlines", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("deadlines", "deleted_at")
