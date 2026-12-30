import uuid
from datetime import datetime

from sqlalchemy import UUID, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.infrastructure.db.orm import BaseORM


class BoardMemberORM(BaseORM):
    __tablename__ = "board_members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("boards.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )


class BoardORM(BaseORM):
    __tablename__ = "boards"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    title: Mapped[str]
    description: Mapped[str | None] = mapped_column(String)
    background: Mapped[str | None] = mapped_column(String)
    is_stared: Mapped[bool] = mapped_column(default=False)  # no feature uses it yet
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    public_hash: Mapped[str | None] = mapped_column(String, unique=True, index=True)
    is_public: Mapped[bool | None] = mapped_column(default=False)

    members: Mapped[list[BoardMemberORM]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", passive_deletes=True
    )


class ListORM(BaseORM):
    __tablename__ = "lists"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    board_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("boards.id", ondelete="CASCADE")
    )
    title: Mapped[str]
    position: Mapped[int] = mapped_column(Integer)


class CardORM(BaseORM):
    __tablename__ = "cards"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    list_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("lists.id", ondelete="CASCADE")
    )
    title: Mapped[str]
    description: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer)
    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    is_completed: Mapped[bool]


# Labels exist in the database only; mapped so alembic does not drop them.
class LabelORM(BaseORM):
    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    color: Mapped[str] = mapped_column(String)


class CardLabelORM(BaseORM):
    __tablename__ = "card_label_rel"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    card_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cards.id", ondelete="CASCADE"), primary_key=True
    )
    label_id: Mapped[int] = mapped_column(ForeignKey("labels.id"), primary_key=True)
