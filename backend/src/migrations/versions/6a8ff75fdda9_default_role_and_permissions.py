"""default_role_and_permissions

Revision ID: 6a8ff75fdda9
Revises: 9dd2881a3d64
Create Date: 2025-05-14 14:05:16.681137

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6a8ff75fdda9"
down_revision: Union[str, None] = "9dd2881a3d64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


USER_PERMISSIONS = [
    ("retrive", "users"),
    *[
        (action, resource)
        for resource in ("boards", "lists", "cards")
        for action in ("retrive", "update", "create", "delete")
    ],
    ("avatar", "storage"),
]
ADMIN_PERMISSIONS = [*USER_PERMISSIONS, ("upload", "storage")]


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    bind.execute(
        sa.text("INSERT INTO permissions (action, resource) VALUES (:a, :r)"),
        [{"a": action, "r": resource} for action, resource in ADMIN_PERMISSIONS],
    )
    bind.execute(sa.text("INSERT INTO roles (name) VALUES ('USER'), ('ADMIN')"))
    bind.execute(
        sa.text(
            """
            INSERT INTO permission_role_rel (role_id, permission_id, id)
            SELECT roles.id, permissions.id, gen_random_uuid()
            FROM roles CROSS JOIN permissions
            WHERE roles.name = 'ADMIN' OR permissions.action <> 'upload'
            """
        )
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM roles")
    op.execute("DELETE FROM permissions")
