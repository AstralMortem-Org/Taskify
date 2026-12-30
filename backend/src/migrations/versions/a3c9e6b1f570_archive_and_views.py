"""Archived cards, saved views.

Revision ID: a3c9e6b1f570
Revises: f7a1d4c02b83
Create Date: 2026-12-30 22:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a3c9e6b1f570"
down_revision: str | None = "f7a1d4c02b83"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "cards", sa.Column("archived_at", sa.TIMESTAMP(timezone=True), nullable=True)
    )
    op.create_index(op.f("ix_cards_assigned_to_id"), "cards", ["assigned_to_id"])
    op.create_table(
        "saved_views",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("filter", postgresql.JSONB(), nullable=False),
        *(
            sa.Column(
                name,
                sa.TIMESTAMP(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            )
            for name in ("created_at", "updated_at")
        ),
        sa.ForeignKeyConstraint(
            ["board_id"],
            ["boards.id"],
            name=op.f("fk_saved_views_board_id_boards"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_saved_views")),
    )
    op.create_index(op.f("ix_saved_views_board_id"), "saved_views", ["board_id"])


def downgrade() -> None:
    op.drop_table("saved_views")
    op.drop_index(op.f("ix_cards_assigned_to_id"), "cards")
    # Archived cards come back to their boards.
    op.drop_column("cards", "archived_at")
