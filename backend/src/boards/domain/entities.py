import secrets
from dataclasses import dataclass, field
from datetime import datetime

from boards.domain.ids import BoardID, CardID, ListID
from shared.domain.entities import IDEntity
from users.domain.ids import UserID


@dataclass(slots=True, eq=False)  # keep IDEntity's id-based __eq__/__hash__
class Board(IDEntity[BoardID]):
    title: str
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
        description: str | None = None,
        background: str | None = None,
    ) -> Board:
        return cls(
            id=BoardID(),
            title=title,
            description=description,
            background=background,
            owner_id=owner_id,
        )

    def is_owned_by(self, user_id: UserID) -> bool:
        return self.owner_id == user_id

    def is_accessible_by(self, user_id: UserID) -> bool:
        return self.is_owned_by(user_id) or user_id in self.member_ids

    def edit(
        self, *, title: str, description: str | None, background: str | None
    ) -> None:
        self.title = title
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
class Card(IDEntity[CardID]):
    list_id: ListID
    title: str
    description: str
    position: int
    assigned_to_id: UserID | None = None
    # Wall-clock time as the user typed it, without a timezone.
    due_date: datetime | None = None
    is_completed: bool = False

    @classmethod
    def create(
        cls, *, list_id: ListID, title: str, position: int, description: str = ""
    ) -> Card:
        return cls(
            id=CardID(),
            list_id=list_id,
            title=title,
            description=description,
            position=position,
        )

    def edit(
        self,
        *,
        title: str,
        description: str,
        assigned_to_id: UserID | None,
        due_date: datetime | None,
        is_completed: bool,
    ) -> None:
        self.title = title
        self.description = description
        self.assigned_to_id = assigned_to_id
        self.due_date = due_date
        self.is_completed = is_completed

    def move_to(self, list_id: ListID) -> None:
        self.list_id = list_id
