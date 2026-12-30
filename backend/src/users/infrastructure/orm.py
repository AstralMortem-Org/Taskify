import uuid
from datetime import datetime

from sqlalchemy import UUID, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.infrastructure.db.orm import BaseORM


class OAuthAccountORM(BaseORM):
    __tablename__ = "oauth_accounts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    oauth_name: Mapped[str] = mapped_column(index=True)
    account_id: Mapped[str] = mapped_column(String(200), index=True)
    account_email: Mapped[str] = mapped_column(index=True)
    access_token: Mapped[str] = mapped_column(String)
    refresh_token: Mapped[str | None] = mapped_column(String)
    expires_at: Mapped[int | None] = mapped_column(Integer)


class UserORM(BaseORM):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    username: Mapped[str] = mapped_column(unique=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String)
    avatar: Mapped[str | None] = mapped_column(String)
    hashed_password: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String(32))
    is_active: Mapped[bool]
    email_verified: Mapped[bool]
    email_notifications: Mapped[bool]
    mcp_enabled: Mapped[bool]

    oauth_accounts: Mapped[list[OAuthAccountORM]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", passive_deletes=True
    )


class ApiTokenORM(BaseORM):
    __tablename__ = "api_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str]
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    access: Mapped[str] = mapped_column(String(16))
    is_enabled: Mapped[bool]
    expires_at: Mapped[datetime | None]
    last_used_at: Mapped[datetime | None]
