"""An image as the background of a board.

Revision ID: b7c3f0e2d514
Revises: a4d8e1b7f396
Create Date: 2027-01-02 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7c3f0e2d514"
down_revision: str | None = "a4d8e1b7f396"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("boards", sa.Column("background_image", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("boards", "background_image")
