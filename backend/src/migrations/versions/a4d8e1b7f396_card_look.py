"""What the cards of a board show.

Revision ID: a4d8e1b7f396
Revises: e2a7c9d4f058
Create Date: 2027-01-01 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a4d8e1b7f396"
down_revision: str | None = "e2a7c9d4f058"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "boards",
        sa.Column(
            "hidden_card_fields",
            postgresql.ARRAY(sa.String(16)),
            server_default="{}",
            nullable=False,
        ),
    )
    op.alter_column("boards", "hidden_card_fields", server_default=None)


def downgrade() -> None:
    op.drop_column("boards", "hidden_card_fields")
