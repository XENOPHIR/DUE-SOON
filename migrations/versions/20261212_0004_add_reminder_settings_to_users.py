"""Add reminder settings and a Telegram chat id to users.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-12 17:46:05.261831
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("report_time", sa.Time(), server_default=sa.text("'09:00'"), nullable=False),
    )
    op.add_column(
        "users",
        sa.Column(
            "remind_hours_before", sa.SmallInteger(), server_default=sa.text("2"), nullable=False
        ),
    )
    op.add_column("users", sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True))
    op.create_unique_constraint(op.f("uq_users_telegram_chat_id"), "users", ["telegram_chat_id"])
    # Autogenerate does not see CHECK constraints added to an existing table
    op.create_check_constraint(
        op.f("ck_users_remind_hours_before_range"),
        "users",
        "remind_hours_before BETWEEN 0 AND 24",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_remind_hours_before_range"), "users", type_="check")
    op.drop_constraint(op.f("uq_users_telegram_chat_id"), "users", type_="unique")
    op.drop_column("users", "telegram_chat_id")
    op.drop_column("users", "remind_hours_before")
    op.drop_column("users", "report_time")
