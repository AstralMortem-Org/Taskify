"""Enum role instead of RBAC tables, storage keys for avatars, cascading deletes.

Revision ID: c41d7e20b9f3
Revises: 6a8ff75fdda9
Create Date: 2026-12-30 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c41d7e20b9f3"
down_revision: str | None = "6a8ff75fdda9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (table, column, referred table)
CASCADES = [
    ("oauth_accounts", "user_id", "users"),
    ("board_members", "board_id", "boards"),
    ("board_members", "user_id", "users"),
    ("lists", "board_id", "boards"),
    ("cards", "list_id", "lists"),
    ("card_label_rel", "card_id", "cards"),
]

EMAIL_COLUMNS = [("users", "email"), ("oauth_accounts", "account_email")]


def _abort_if_any(problem: str, query: str) -> None:
    count = op.get_bind().scalar(sa.text(query))
    if count:
        raise RuntimeError(f"{count} {problem}; fix them before migrating")


def _recreate_foreign_keys(ondelete: str | None) -> None:
    # Names differ between databases: older ones were created without the
    # metadata naming convention.
    inspector = sa.inspect(op.get_bind())
    for table, column, referred in CASCADES:
        for key in inspector.get_foreign_keys(table):
            if key["constrained_columns"] == [column]:
                op.drop_constraint(op.f(str(key["name"])), table, type_="foreignkey")
        op.create_foreign_key(
            op.f(f"fk_{table}_{column}_{referred}"),
            table,
            referred,
            [column],
            ["id"],
            ondelete=ondelete,
        )


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            name,
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade() -> None:
    _abort_if_any(
        "user(s) with a role other than USER or ADMIN",
        "SELECT count(*) FROM users JOIN roles ON roles.id = users.role_id "
        "WHERE roles.name NOT IN ('USER', 'ADMIN')",
    )
    _abort_if_any(
        "OAuth account(s) of a provider other than github",
        "SELECT count(*) FROM oauth_accounts WHERE oauth_name <> 'github'",
    )
    for table, column in EMAIL_COLUMNS:
        # The application only accepts normalized addresses.
        op.execute(f"UPDATE {table} SET {column} = lower(trim({column}))")
        _abort_if_any(
            f"invalid address(es) in {table}.{column}",
            f"SELECT count(*) FROM {table} "
            rf"WHERE {column} !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'",
        )

    op.add_column("users", sa.Column("role", sa.String(length=32), nullable=True))
    op.execute(
        "UPDATE users SET role = lower(roles.name) "
        "FROM roles WHERE roles.id = users.role_id"
    )
    op.alter_column("users", "role", nullable=False)
    op.drop_column("users", "role_id")
    op.drop_table("permission_role_rel")
    op.drop_table("permissions")
    op.drop_table("roles")

    # "<bucket>/<key>?<query>" -> "<key>"
    op.execute(
        "UPDATE users SET avatar = nullif("
        "regexp_replace(split_part(avatar, '?', 1), '^[^/]+/', ''), '')"
    )

    _recreate_foreign_keys(ondelete="CASCADE")


def downgrade() -> None:
    """Restores the schema and default roles; avatars keep their bare keys."""
    _recreate_foreign_keys(ondelete=None)

    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("resource", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=255), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)
    op.create_table(
        "permission_role_rel",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["permission_id"], ["permissions.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("role_id", "permission_id", "id"),
    )
    op.execute("INSERT INTO roles (name) VALUES ('USER'), ('ADMIN')")
    op.add_column("users", sa.Column("role_id", sa.Integer(), nullable=True))
    op.execute(
        "UPDATE users SET role_id = roles.id "
        "FROM roles WHERE roles.name = upper(users.role)"
    )
    op.alter_column("users", "role_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_users_role_id_roles"), "users", "roles", ["role_id"], ["id"]
    )
    op.drop_column("users", "role")
