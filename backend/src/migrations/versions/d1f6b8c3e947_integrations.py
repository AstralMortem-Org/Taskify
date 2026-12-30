"""API tokens, webhooks, GitHub links and automations.

Revision ID: d1f6b8c3e947
Revises: c5e7a9d3b824
Create Date: 2026-12-31 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d1f6b8c3e947"
down_revision: str | None = "c5e7a9d3b824"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _table(name: str, *items: sa.schema.SchemaItem) -> None:
    now = sa.text("now()")
    stamp = sa.TIMESTAMP(timezone=True)
    op.create_table(
        name,
        sa.Column("id", sa.UUID(), nullable=False),
        *items,
        sa.Column("created_at", stamp, server_default=now, nullable=False),
        sa.Column("updated_at", stamp, server_default=now, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{name}")),
    )


def _owner(table: str, column: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{target}.id"],
        name=op.f(f"fk_{table}_{column}_{target}"),
        ondelete="CASCADE",
    )


def upgrade() -> None:
    stamp = sa.TIMESTAMP(timezone=True)
    _table(
        "api_tokens",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("last_used_at", stamp, nullable=True),
        _owner("api_tokens", "user_id", "users"),
        sa.UniqueConstraint("token_hash", name=op.f("uq_api_tokens_token_hash")),
    )
    op.create_index(op.f("ix_api_tokens_user_id"), "api_tokens", ["user_id"])
    _table(
        "dev_links",
        sa.Column("card_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("url", sa.String(2000), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("state", sa.String(16), nullable=True),
        _owner("dev_links", "card_id", "cards"),
        sa.UniqueConstraint("card_id", "url", name=op.f("uq_dev_links_card_id")),
    )
    _table(
        "github_connections",
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("created_by_id", sa.UUID(), nullable=False),
        _owner("github_connections", "board_id", "boards"),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_github_connections_created_by_id_users"),
        ),
        sa.UniqueConstraint("board_id", name=op.f("uq_github_connections_board_id")),
    )
    _table(
        "webhooks",
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("url", sa.String(2000), nullable=False),
        sa.Column("last_sent_at", stamp, nullable=True),
        sa.Column("last_status", sa.Integer(), nullable=True),
        sa.Column("last_error", sa.String(255), nullable=True),
        _owner("webhooks", "board_id", "boards"),
    )
    op.create_index(op.f("ix_webhooks_board_id"), "webhooks", ["board_id"])
    _table(
        "webhook_deliveries",
        sa.Column("webhook_id", sa.UUID(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("tries", sa.Integer(), nullable=False),
        sa.Column("due_at", stamp, nullable=False),
        _owner("webhook_deliveries", "webhook_id", "webhooks"),
    )
    for column in ("webhook_id", "due_at"):
        op.create_index(
            op.f(f"ix_webhook_deliveries_{column}"), "webhook_deliveries", [column]
        )
    _table(
        "automations",
        sa.Column("board_id", sa.UUID(), nullable=False),
        sa.Column("trigger", sa.String(32), nullable=False),
        sa.Column("trigger_list_id", sa.UUID(), nullable=True),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("value", sa.String(255), nullable=True),
        _owner("automations", "board_id", "boards"),
        _owner("automations", "trigger_list_id", "lists"),
    )
    for column in ("board_id", "trigger_list_id"):
        op.create_index(op.f(f"ix_automations_{column}"), "automations", [column])


def downgrade() -> None:
    for table in (
        "automations",
        "webhook_deliveries",
        "webhooks",
        "github_connections",
        "dev_links",
        "api_tokens",
    ):
        op.drop_table(table)
