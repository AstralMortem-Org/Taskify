from dataclasses import dataclass
from datetime import datetime

from boards.domain.ids import BoardID, CardID, ListID
from shared.application.commands import Command
from users.domain.ids import UserID


@dataclass(slots=True, frozen=True)
class CreateBoardCommand(Command):
    user_id: UserID
    title: str
    description: str | None
    background: str | None


@dataclass(slots=True, frozen=True)
class EditBoardCommand(Command):
    user_id: UserID
    board_id: BoardID
    title: str
    description: str | None
    background: str | None


@dataclass(slots=True, frozen=True)
class DeleteBoardCommand(Command):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class SetBoardVisibilityCommand(Command):
    user_id: UserID
    board_id: BoardID
    is_public: bool


@dataclass(slots=True, frozen=True)
class AddMemberCommand(Command):
    user_id: UserID
    board_id: BoardID
    member_id: UserID


@dataclass(slots=True, frozen=True)
class RemoveMemberCommand(Command):
    user_id: UserID
    board_id: BoardID
    member_id: UserID


@dataclass(slots=True, frozen=True)
class CreateListCommand(Command):
    user_id: UserID
    board_id: BoardID
    title: str


@dataclass(slots=True, frozen=True)
class RenameListCommand(Command):
    user_id: UserID
    list_id: ListID
    title: str


@dataclass(slots=True, frozen=True)
class MoveListCommand(Command):
    user_id: UserID
    list_id: ListID
    position: int


@dataclass(slots=True, frozen=True)
class DeleteListCommand(Command):
    user_id: UserID
    list_id: ListID


@dataclass(slots=True, frozen=True)
class CreateCardCommand(Command):
    user_id: UserID
    list_id: ListID
    title: str
    description: str


@dataclass(slots=True, frozen=True)
class EditCardCommand(Command):
    user_id: UserID
    card_id: CardID
    title: str
    description: str
    assigned_to_id: UserID | None
    due_date: datetime | None
    is_completed: bool


@dataclass(slots=True, frozen=True)
class MoveCardCommand(Command):
    user_id: UserID
    card_id: CardID
    list_id: ListID
    position: int


@dataclass(slots=True, frozen=True)
class DeleteCardCommand(Command):
    user_id: UserID
    card_id: CardID
