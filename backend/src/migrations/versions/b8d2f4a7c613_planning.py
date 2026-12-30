"""Sprints, backlog, estimates, parents, card links, column categories.

Revision ID: b8d2f4a7c613
Revises: a3c9e6b1f570
Create Date: 2026-12-30 23:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b8d2f4a7c613"
down_revision: str | None = "a3c9e6b1f570"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> tuple[sa.Column, ...]:
    return tuple(
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    )


def upgrade() -> None:
    op.create_table(
        "sprints",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["board_id"],
            ["boards.id"],
            name=op.f("fk_sprints_board_id_boards"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sprints")),
    )
    op.create_index(op.f("ix_sprints_board_id"), "sprints", ["board_id"])
    op.create_index(
        "uq_sprints_active_board",
        "sprints",
        ["board_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_table(
        "card_links",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("source_id", sa.UUID(), nullable=False),
        sa.Column("target_id", sa.UUID(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["cards.id"],
            name=op.f("fk_card_links_source_id_cards"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_id"],
            ["cards.id"],
            name=op.f("fk_card_links_target_id_cards"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_card_links")),
        sa.UniqueConstraint(
            "source_id", "target_id", "kind", name=op.f("uq_card_links_source_id")
        ),
    )
    op.create_index(op.f("ix_card_links_target_id"), "card_links", ["target_id"])

    op.add_column("lists", sa.Column("category", sa.String(16), nullable=True))
    op.add_column("lists", sa.Column("card_limit", sa.Integer(), nullable=True))
    # A guess from the usual names; anybody can correct it in the column's settings.
    op.execute(
        """
        UPDATE lists SET category = CASE
            WHEN lower(trim(title)) IN
                ('done', 'complete', 'completed', 'closed', 'finished') THEN 'done'
            WHEN lower(trim(title)) IN
                ('in progress', 'doing', 'review', 'in review', 'testing')
                THEN 'in_progress'
            ELSE 'todo'
        END
        """
    )
    op.alter_column("lists", "category", nullable=False)

    op.add_column("cards", sa.Column("estimate", sa.Integer(), nullable=True))
    op.add_column("cards", sa.Column("parent_id", sa.UUID(), nullable=True))
    op.add_column("cards", sa.Column("sprint_id", sa.UUID(), nullable=True))
    op.add_column(
        "cards",
        sa.Column("in_backlog", sa.Boolean(), server_default="false", nullable=False),
    )
    op.alter_column("cards", "in_backlog", server_default=None)
    op.add_column("cards", sa.Column("rank", sa.Integer(), nullable=True))
    op.execute("UPDATE cards SET rank = number")
    op.alter_column("cards", "rank", nullable=False)
    for column, table in (("parent_id", "cards"), ("sprint_id", "sprints")):
        op.create_foreign_key(
            op.f(f"fk_cards_{column}_{table}"),
            "cards",
            table,
            [column],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_index(op.f(f"ix_cards_{column}"), "cards", [column])


def downgrade() -> None:
    # Backlog cards and those of planned sprints come back to their boards.
    for column, table in (("parent_id", "cards"), ("sprint_id", "sprints")):
        op.drop_index(op.f(f"ix_cards_{column}"), "cards")
        op.drop_constraint(
            op.f(f"fk_cards_{column}_{table}"), "cards", type_="foreignkey"
        )
    for column in ("rank", "in_backlog", "sprint_id", "parent_id", "estimate"):
        op.drop_column("cards", column)
    op.drop_column("lists", "card_limit")
    op.drop_column("lists", "category")
    # The older code knows neither.
    op.execute("UPDATE cards SET type = 'task' WHERE type IN ('epic', 'subtask')")
    op.drop_table("card_links")
    op.drop_table("sprints")
