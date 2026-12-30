import uuid
from datetime import datetime

from sqlalchemy import UUID, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from shared.infrastructure.db.orm import BaseORM


class NotificationORM(BaseORM):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id_created_at", "user_id", "created_at"),
        Index(
            "ix_notifications_to_email",
            "created_at",
            postgresql_where=text("read_at IS NULL AND emailed_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    kind: Mapped[str] = mapped_column(String(16))
    subject_id: Mapped[uuid.UUID]
    text: Mapped[str] = mapped_column(Text)
    link: Mapped[str]
    read_at: Mapped[datetime | None]
    emailed_at: Mapped[datetime | None]
