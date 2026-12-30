"""Access, expiry and switch of API tokens; MCP switch of users.

Revision ID: e2a7c9d4f058
Revises: d1f6b8c3e947
Create Date: 2026-12-31 18:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e2a7c9d4f058"
down_revision: str | None = "d1f6b8c3e947"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _add_filled(table: str, name: str, type_: sa.types.TypeEngine, value: str) -> None:
    op.add_column(
        table, sa.Column(name, type_, server_default=sa.text(value), nullable=False)
    )
    op.alter_column(table, name, server_default=None)


def upgrade() -> None:
    _add_filled("users", "mcp_enabled", sa.Boolean(), "false")
    _add_filled("api_tokens", "access", sa.String(16), "'full'")
    _add_filled("api_tokens", "is_enabled", sa.Boolean(), "true")
    op.add_column(
        "api_tokens",
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=True),
    )


def downgrade() -> None:
    for column in ("expires_at", "is_enabled", "access"):
        op.drop_column("api_tokens", column)
    op.drop_column("users", "mcp_enabled")
