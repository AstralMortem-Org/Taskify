"""Card keys, types, priorities, labels, checklists, comments, attachments, activity.

Revision ID: d2a90b51c7e4
Revises: c41d7e20b9f3
Create Date: 2026-12-30 15:00:00

"""

import re
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d2a90b51c7e4"
down_revision: str | None = "c41d7e20b9f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid(name: str, *constraints: sa.ForeignKey, **options) -> sa.Column:
    return sa.Column(name, sa.UUID(), *constraints, **{"nullable": False} | options)


def _reference(table: str, column: str, referred: str, ondelete: str | None = None):
    return sa.ForeignKeyConstraint(
        [column],
        [f"{referred}.id"],
        name=op.f(f"fk_{table}_{column}_{referred}"),
        ondelete=ondelete,
    )


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def _board_key(title: str) -> str:
    # A copy of boards.domain.keys: a migration must not change with the code.
    words = re.findall(r"[^\W\d_]+", title)
    if len(words) > 1:
        key = "".join(word[0] for word in words)
    else:
        key = words[0][:4] if words else ""
    key = key.upper()[:10]
    return key if len(key) > 1 else "TASK"


def _replace_label_tables() -> None:
    # No release ever wrote to these, and a label without a board has no owner.
    for table in ("card_label_rel", "labels"):
        if op.get_bind().scalar(sa.text(f"SELECT count(*) FROM {table}")):
            raise RuntimeError(f"{table} is not empty; move its rows before migrating")
        op.drop_table(table)
    op.create_table(
        "labels",
        _uuid("id"),
        _uuid("board_id"),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("color", sa.String(7), nullable=False),
        *_timestamps(),
        _reference("labels", "board_id", "boards", "CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_labels")),
    )
    op.create_index(op.f("ix_labels_board_id"), "labels", ["board_id"])
    op.create_table(
        "card_labels",
        _uuid("card_id"),
        _uuid("label_id"),
        *_timestamps(),
        _reference("card_labels", "card_id", "cards", "CASCADE"),
        _reference("card_labels", "label_id", "labels", "CASCADE"),
        sa.PrimaryKeyConstraint("card_id", "label_id", name=op.f("pk_card_labels")),
    )
    op.create_index(op.f("ix_card_labels_label_id"), "card_labels", ["label_id"])


def _extend_boards_and_cards() -> None:
    bind = op.get_bind()
    op.add_column("boards", sa.Column("key", sa.String(10), nullable=True))
    op.add_column(
        "boards",
        sa.Column(
            "next_card_number", sa.Integer(), server_default="1", nullable=False
        ),
    )
    for id, title in bind.execute(sa.text("SELECT id, title FROM boards")).all():
        bind.execute(
            sa.text("UPDATE boards SET key = :key WHERE id = :id"),
            {"key": _board_key(title), "id": id},
        )
    op.alter_column("boards", "key", nullable=False)

    op.add_column("cards", _uuid("board_id", nullable=True))
    op.add_column("cards", sa.Column("number", sa.Integer(), nullable=True))
    for name, type, default in (
        ("type", sa.String(16), "task"),
        ("priority", sa.String(16), "medium"),
        ("version", sa.Integer(), "1"),
    ):
        op.add_column(
            "cards", sa.Column(name, type, server_default=default, nullable=False)
        )
        op.alter_column("cards", name, server_default=None)
    op.execute(
        """
        UPDATE cards SET board_id = numbered.board_id, number = numbered.number
        FROM (
            SELECT cards.id, lists.board_id, row_number() OVER (
                PARTITION BY lists.board_id ORDER BY cards.created_at, cards.id
            ) AS number
            FROM cards JOIN lists ON lists.id = cards.list_id
        ) AS numbered
        WHERE cards.id = numbered.id
        """
    )
    op.execute(
        """
        UPDATE boards SET next_card_number = counted.total + 1
        FROM (SELECT board_id, count(*) AS total FROM cards GROUP BY board_id) counted
        WHERE boards.id = counted.board_id
        """
    )
    op.alter_column("cards", "board_id", nullable=False)
    op.alter_column("cards", "number", nullable=False)
    op.create_foreign_key(
        op.f("fk_cards_board_id_boards"),
        "cards",
        "boards",
        ["board_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        op.f("uq_cards_board_id"), "cards", ["board_id", "number"]
    )
    op.create_index(op.f("ix_cards_list_id"), "cards", ["list_id"])


def _create_card_child(table: str, *columns: sa.Column, user: str | None = None):
    references = [_reference(table, user, "users")] if user else []
    op.create_table(
        table,
        _uuid("id"),
        _uuid("card_id"),
        *([_uuid(user)] if user else []),
        *columns,
        *_timestamps(),
        _reference(table, "card_id", "cards", "CASCADE"),
        *references,
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{table}")),
    )
    op.create_index(op.f(f"ix_{table}_card_id"), table, ["card_id"])


def upgrade() -> None:
    _extend_boards_and_cards()
    _replace_label_tables()
    _create_card_child(
        "checklist_items",
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_done", sa.Boolean(), nullable=False),
    )
    _create_card_child(
        "comments",
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("edited_at", sa.TIMESTAMP(timezone=True), nullable=True),
        user="author_id",
    )
    _create_card_child(
        "attachments",
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(255), nullable=False),
        sa.Column("size", sa.BigInteger(), nullable=False),
        sa.Column("storage_key", sa.String(255), nullable=False),
        user="uploaded_by_id",
    )
    op.create_table(
        "activities",
        _uuid("id"),
        _uuid("board_id"),
        _uuid("card_id", nullable=True),
        _uuid("actor_id"),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
        *_timestamps(),
        _reference("activities", "board_id", "boards", "CASCADE"),
        _reference("activities", "card_id", "cards", "SET NULL"),
        _reference("activities", "actor_id", "users"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activities")),
    )
    op.create_index(op.f("ix_activities_board_id"), "activities", ["board_id"])
    op.create_index(op.f("ix_activities_card_id"), "activities", ["card_id"])


def downgrade() -> None:
    for table in (
        "activities",
        "attachments",
        "comments",
        "checklist_items",
        "card_labels",
        "labels",
    ):
        op.drop_table(table)
    op.create_table(
        "labels",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("color", sa.String(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_labels")),
    )
    op.create_table(
        "card_label_rel",
        _uuid("id"),
        _uuid("card_id"),
        sa.Column("label_id", sa.Integer(), nullable=False),
        *_timestamps(),
        _reference("card_label_rel", "card_id", "cards", "CASCADE"),
        _reference("card_label_rel", "label_id", "labels"),
        sa.PrimaryKeyConstraint(
            "id", "card_id", "label_id", name=op.f("pk_card_label_rel")
        ),
    )
    op.drop_index(op.f("ix_cards_list_id"), "cards")
    op.drop_constraint(op.f("uq_cards_board_id"), "cards", type_="unique")
    for column in ("version", "priority", "type", "number", "board_id"):
        op.drop_column("cards", column)
    for column in ("next_card_number", "key"):
        op.drop_column("boards", column)
