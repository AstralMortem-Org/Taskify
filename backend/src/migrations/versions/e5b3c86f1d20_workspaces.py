"""Workspaces, invitations, board roles, verified emails.

Revision ID: e5b3c86f1d20
Revises: d2a90b51c7e4
Create Date: 2026-12-30 19:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5b3c86f1d20"
down_revision: str | None = "d2a90b51c7e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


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


def _add_filled(table: str, column: sa.Column, value: str) -> None:
    """Adds a NOT NULL column; ``value`` fills existing rows and leaves no default."""
    column.server_default = sa.DefaultClause(sa.text(value))
    op.add_column(table, column)
    op.alter_column(table, column.name, server_default=None)


def _create_tables() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
    )
    op.create_table(
        "workspace_members",
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_workspace_members_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_workspace_members_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "workspace_id", "user_id", name=op.f("pk_workspace_members")
        ),
    )
    op.create_index(
        op.f("ix_workspace_members_user_id"), "workspace_members", ["user_id"]
    )
    op.create_table(
        "invitations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name=op.f("fk_invitations_workspace_id_workspaces"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitations")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_invitations_token_hash")),
    )
    op.create_index(
        op.f("ix_invitations_workspace_id"), "invitations", ["workspace_id"]
    )


def upgrade() -> None:
    _create_tables()

    # One workspace per owner, with nobody else in it: access stays as it was.
    op.add_column("boards", sa.Column("workspace_id", sa.UUID(), nullable=True))
    op.execute(
        """
        WITH owners AS (
            SELECT DISTINCT owner_id, gen_random_uuid() AS workspace_id
            FROM (SELECT DISTINCT owner_id FROM boards) AS distinct_owners
        ), created AS (
            INSERT INTO workspaces (id, name)
            SELECT workspace_id, 'My workspace' FROM owners
        ), joined AS (
            INSERT INTO workspace_members (workspace_id, user_id, role)
            SELECT workspace_id, owner_id, 'admin' FROM owners
        )
        UPDATE boards SET workspace_id = owners.workspace_id, updated_at = updated_at
        FROM owners WHERE boards.owner_id = owners.owner_id
        """
    )
    op.alter_column("boards", "workspace_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_boards_workspace_id_workspaces"),
        "boards",
        "workspaces",
        ["workspace_id"],
        ["id"],
    )
    op.create_index(op.f("ix_boards_workspace_id"), "boards", ["workspace_id"])
    _add_filled("boards", sa.Column("is_shared", sa.Boolean(), nullable=False), "false")
    _add_filled(
        "board_members", sa.Column("role", sa.String(16), nullable=False), "'editor'"
    )

    _add_filled(
        "users", sa.Column("email_verified", sa.Boolean(), nullable=False), "false"
    )
    # GitHub only ever handed us addresses it had verified itself.
    op.execute(
        """
        UPDATE users SET email_verified = true
        WHERE EXISTS (
            SELECT 1 FROM oauth_accounts
            WHERE oauth_accounts.user_id = users.id
            AND lower(oauth_accounts.account_email) = users.email
        )
        """
    )


def downgrade() -> None:
    # Boards go back to their owners; who else was in the workspace is lost.
    op.drop_column("users", "email_verified")
    op.drop_column("board_members", "role")
    op.drop_column("boards", "is_shared")
    op.drop_index(op.f("ix_boards_workspace_id"), "boards")
    op.drop_constraint(
        op.f("fk_boards_workspace_id_workspaces"), "boards", type_="foreignkey"
    )
    op.drop_column("boards", "workspace_id")
    for table in ("invitations", "workspace_members", "workspaces"):
        op.drop_table(table)
