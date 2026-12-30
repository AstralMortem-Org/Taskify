"""The day of a worklog, and what a workspace expects and shows of logged time.

Revision ID: d4b8e2c6a175
Revises: c1f5a9d37e62
Create Date: 2027-01-04 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d4b8e2c6a175"
down_revision: str | None = "c1f5a9d37e62"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("worklogs", sa.Column("day", sa.Date(), nullable=True))
    op.execute("UPDATE worklogs SET day = (created_at AT TIME ZONE 'UTC')::date")
    op.alter_column("worklogs", "day", nullable=False)
    op.create_index(op.f("ix_worklogs_day"), "worklogs", ["day"])
    op.add_column(
        "workspaces",
        sa.Column("workday_minutes", sa.Integer(), server_default="480", nullable=False),
    )
    op.add_column(
        "workspaces",
        sa.Column(
            "members_see_time", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_column("workspaces", "members_see_time")
    op.drop_column("workspaces", "workday_minutes")
    op.drop_index(op.f("ix_worklogs_day"), table_name="worklogs")
    op.drop_column("worklogs", "day")
