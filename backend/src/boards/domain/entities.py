import secrets
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from boards.domain.enums import ActivityKind, CardPriority, CardType
from boards.domain.ids import (
    ActivityID,
    AttachmentID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    ListID,
)
from boards.domain.keys import key_from_title
from shared.domain import clock
from shared.domain.entities import IDEntity
from users.domain.ids import UserID


@dataclass(slots=True, eq=False)  # keep IDEntity's id-based __eq__/__hash__
class Board(IDEntity[BoardID]):
    title: str
    # Prefix of the card keys: ROAD in ROAD-42.
    key: str
    description: str | None
    background: str | None
    owner_id: UserID
    is_public: bool = False
    public_hash: str | None = None
    member_ids: set[UserID] = field(default_factory=set)

    @classmethod
    def create(
        cls,
        *,
        owner_id: UserID,
        title: str,
        key: str | None = None,
        description: str | None = None,
        background: str | None = None,
    ) -> Board:
        return cls(
            id=BoardID(),
            title=title,
            key=key or key_from_title(title),
            description=description,
            background=background,
            owner_id=owner_id,
        )

    def is_owned_by(self, user_id: UserID) -> bool:
        return self.owner_id == user_id

    def is_accessible_by(self, user_id: UserID) -> bool:
        return self.is_owned_by(user_id) or user_id in self.member_ids

    def edit(
        self,
        *,
        title: str,
        key: str | None,
        description: str | None,
        background: str | None,
    ) -> None:
        self.title = title
        self.key = key or self.key
        self.description = description
        self.background = background

    def add_member(self, user_id: UserID) -> None:
        if not self.is_owned_by(user_id):
            self.member_ids.add(user_id)

    def remove_member(self, user_id: UserID) -> None:
        self.member_ids.discard(user_id)

    def publish(self) -> None:
        """Every publication gets a new link, so old ones stay revoked."""
        if not self.is_public:
            self.is_public = True
            self.public_hash = secrets.token_urlsafe(16)

    def unpublish(self) -> None:
        self.is_public = False


@dataclass(slots=True, eq=False)
class BoardList(IDEntity[ListID]):
    board_id: BoardID
    title: str
    position: int

    @classmethod
    def create(cls, *, board_id: BoardID, title: str, position: int) -> BoardList:
        return cls(id=ListID(), board_id=board_id, title=title, position=position)

    def rename(self, title: str) -> None:
        self.title = title


@dataclass(slots=True, eq=False)
class Label(IDEntity[LabelID]):
    board_id: BoardID
    name: str
    color: str

    @classmethod
    def create(cls, *, board_id: BoardID, name: str, color: str) -> Label:
        return cls(id=LabelID(), board_id=board_id, name=name, color=color)

    def edit(self, *, name: str, color: str) -> None:
        self.name = name
        self.color = color


@dataclass(slots=True, frozen=True)
class CardFields:
    """Everything a user edits on a card in one save."""

    title: str
    description: str
    type: CardType
    priority: CardPriority
    assigned_to_id: UserID | None
    # Wall-clock time as the user typed it, without a timezone.
    due_date: datetime | None
    is_completed: bool
    label_ids: frozenset[LabelID]


@dataclass(slots=True, eq=False)
class Card(IDEntity[CardID]):
    board_id: BoardID
    list_id: ListID
    number: int
    title: str
    description: str
    position: int
    type: CardType = CardType.TASK
    priority: CardPriority = CardPriority.MEDIUM
    assigned_to_id: UserID | None = None
    due_date: datetime | None = None
    is_completed: bool = False
    label_ids: frozenset[LabelID] = frozenset()
    # Grows with every edit, so a save based on an outdated copy can be refused.
    version: int = 1

    @classmethod
    def create(
        cls,
        *,
        board_id: BoardID,
        list_id: ListID,
        number: int,
        title: str,
        position: int,
        description: str = "",
    ) -> Card:
        return cls(
            id=CardID(),
            board_id=board_id,
            list_id=list_id,
            number=number,
            title=title,
            description=description,
            position=position,
        )

    @property
    def fields(self) -> CardFields:
        return CardFields(
            **{name: getattr(self, name) for name in CardFields.__slots__}
        )

    def edit(self, new: CardFields) -> list[str]:
        """Returns the names of the fields that changed."""
        old = self.fields
        changed = [
            name
            for name in CardFields.__slots__
            if getattr(old, name) != getattr(new, name)
        ]
        for name in changed:
            setattr(self, name, getattr(new, name))
        if changed:
            self.version += 1
        return changed

    def move_to(self, list_id: ListID) -> None:
        self.list_id = list_id


@dataclass(slots=True, eq=False)
class ChecklistItem(IDEntity[ChecklistItemID]):
    card_id: CardID
    title: str
    position: int
    is_done: bool = False

    @classmethod
    def create(cls, *, card_id: CardID, title: str, position: int) -> ChecklistItem:
        return cls(
            id=ChecklistItemID(), card_id=card_id, title=title, position=position
        )

    def edit(self, *, title: str, is_done: bool) -> None:
        self.title = title
        self.is_done = is_done


@dataclass(slots=True, eq=False)
class Comment(IDEntity[CommentID]):
    card_id: CardID
    author_id: UserID
    body: str
    created_at: datetime
    edited_at: datetime | None = None

    @classmethod
    def create(cls, *, card_id: CardID, author_id: UserID, body: str) -> Comment:
        return cls(
            id=CommentID(),
            card_id=card_id,
            author_id=author_id,
            body=body,
            created_at=clock.now(),
        )

    def is_written_by(self, user_id: UserID) -> bool:
        return self.author_id == user_id

    def edit(self, body: str) -> None:
        if body != self.body:
            self.body = body
            self.edited_at = clock.now()


@dataclass(slots=True, eq=False)
class Attachment(IDEntity[AttachmentID]):
    card_id: CardID
    uploaded_by_id: UserID
    filename: str
    content_type: str
    size: int
    storage_key: str
    created_at: datetime

    @classmethod
    def create(
        cls,
        *,
        card: Card,
        uploaded_by_id: UserID,
        filename: str,
        content_type: str,
        size: int,
    ) -> Attachment:
        id = AttachmentID()
        return cls(
            id=id,
            card_id=card.id,
            uploaded_by_id=uploaded_by_id,
            filename=filename,
            content_type=content_type,
            size=size,
            # The name a user chose never becomes part of the key.
            storage_key=f"attachments/{card.board_id}/{card.id}/{id}",
            created_at=clock.now(),
        )


@dataclass(slots=True, eq=False)
class Activity(IDEntity[ActivityID]):
    """One thing that happened to a card. Written once, never changed."""

    board_id: BoardID
    card_id: CardID | None  # None once the card is deleted
    actor_id: UserID
    kind: ActivityKind
    data: dict[str, Any]
    created_at: datetime

    @classmethod
    def record(
        cls, card: Card, actor_id: UserID, kind: ActivityKind, **data: Any
    ) -> Activity:
        return cls(
            id=ActivityID(),
            board_id=card.board_id,
            card_id=None if kind is ActivityKind.DELETED else card.id,
            actor_id=actor_id,
            kind=kind,
            data={"card_number": card.number, "card_title": card.title, **data},
            created_at=clock.now(),
        )
