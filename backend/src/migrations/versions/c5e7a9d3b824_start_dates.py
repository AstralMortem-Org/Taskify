"""Start dates of cards.

Revision ID: c5e7a9d3b824
Revises: b8d2f4a7c613
Create Date: 2026-12-31 00:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c5e7a9d3b824"
down_revision: str | None = "b8d2f4a7c613"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("cards", sa.Column("start_date", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("cards", "start_date")
