"""Time spent on cards, and the timers that measure it.

Revision ID: c1f5a9d37e62
Revises: b7c3f0e2d514
Create Date: 2027-01-03 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c1f5a9d37e62"
down_revision: str | None = "b7c3f0e2d514"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade() -> None:
    op.create_table(
        "worklogs",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column(
            "card_id",
            sa.UUID(),
            sa.ForeignKey("cards.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("author_id", sa.UUID(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "card_timers",
        sa.Column(
            "user_id",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "card_id",
            sa.UUID(),
            sa.ForeignKey("cards.id", ondelete="CASCADE"),
            primary_key=True,
            index=True,
        ),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=True),
        *_timestamps(),
    )


def downgrade() -> None:
    op.drop_table("card_timers")
    op.drop_table("worklogs")
