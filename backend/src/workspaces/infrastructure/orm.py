import uuid
from datetime import datetime

from sqlalchemy import UUID, ForeignKey, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.infrastructure.db.orm import BaseORM


class WorkspaceMemberORM(BaseORM):
    __tablename__ = "workspace_members"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    role: Mapped[str] = mapped_column(String(16))


class WorkspaceORM(BaseORM):
    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    name: Mapped[str]
    workday_minutes: Mapped[int] = mapped_column(Integer, server_default="480")
    members_see_time: Mapped[bool] = mapped_column(server_default=false())

    members: Mapped[list[WorkspaceMemberORM]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", passive_deletes=True
    )


class InvitationORM(BaseORM):
    __tablename__ = "invitations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    email: Mapped[str]
    role: Mapped[str] = mapped_column(String(16))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]
    accepted_at: Mapped[datetime | None]
