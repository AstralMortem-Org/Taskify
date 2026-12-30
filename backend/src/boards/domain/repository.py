from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from boards.domain.entities import (
    Activity,
    Attachment,
    Board,
    BoardList,
    Card,
    ChecklistItem,
    Comment,
    Label,
    SavedView,
)
from boards.domain.ids import (
    ActivityID,
    AttachmentID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    ListID,
    ViewID,
)
from shared.domain.repository import IRepository
from users.domain.ids import UserID
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


class IBoardRepository(IRepository[Board, BoardID], Protocol):
    async def take_card_number(self, board_id: BoardID) -> int:
        """Reserves the next card number; concurrent callers get different ones."""
        ...

    async def get_public(self, public_hash: str) -> Board | None: ...
    async def list_accessible(
        self, user_id: UserID, roles: Mapping[WorkspaceID, WorkspaceRole]
    ) -> list[Board]:
        """Those the user has any right to, the most recently edited first."""
        ...


@dataclass(slots=True, frozen=True)
class FoundCard:
    card: Card
    board_title: str
    board_key: str
    list_title: str


class IListRepository(IRepository[BoardList, ListID], Protocol):
    """Lists come back ordered by position."""

    async def list_by_board(self, board_id: BoardID) -> list[BoardList]: ...
    async def save_positions(self, lists: Sequence[BoardList]) -> None: ...


@dataclass(slots=True, frozen=True)
class CardCounts:
    comments: int = 0
    attachments: int = 0
    checklist_total: int = 0
    checklist_done: int = 0


class ICardRepository(IRepository[Card, CardID], Protocol):
    """Cards come back ordered by position, without archived ones unless named so."""

    async def get_locked(self, id: CardID) -> Card | None:
        """Like get(), but makes other get_locked() callers wait for the commit."""
        ...

    async def count_details(self, board_id: BoardID) -> dict[CardID, CardCounts]:
        """Only cards that have any comments, attachments or checklist items."""
        ...

    async def claim_due(
        self, *, after: datetime, until: datetime, limit: int
    ) -> list[Card]:
        """Open cards due in that time and not claimed for this due date before."""
        ...

    async def list_by_board(self, board_id: BoardID) -> list[Card]: ...
    async def list_by_list(self, list_id: ListID) -> list[Card]: ...
    async def list_archived(
        self, *, board_id: BoardID | None = None, list_id: ListID | None = None
    ) -> list[Card]:
        """The latest first."""
        ...

    async def search(
        self,
        user_id: UserID,
        roles: Mapping[WorkspaceID, WorkspaceRole],
        *,
        text: str,
        open_and_assigned_to: UserID | None,
        limit: int,
    ) -> list[FoundCard]:
        """On every board the user has any right to. All words of ``text`` must occur,
        or it is a card key. Archived cards are found by text only."""
        ...

    async def save_positions(self, cards: Sequence[Card]) -> None:
        """Persists both the position and the list of every card."""
        ...


class IViewRepository(IRepository[SavedView, ViewID], Protocol):
    async def list_by_board(self, board_id: BoardID) -> list[SavedView]: ...


class IWatcherRepository(Protocol):
    async def add(self, card_id: CardID, user_ids: Iterable[UserID]) -> None:
        """Those who already watch the card stay as they are."""
        ...

    async def remove(self, card_id: CardID, user_id: UserID) -> None: ...
    async def list_by_card(self, card_id: CardID) -> set[UserID]: ...


class ILabelRepository(IRepository[Label, LabelID], Protocol):
    async def list_by_board(self, board_id: BoardID) -> list[Label]: ...


class IChecklistRepository(IRepository[ChecklistItem, ChecklistItemID], Protocol):
    async def list_by_card(self, card_id: CardID) -> list[ChecklistItem]: ...


class ICommentRepository(IRepository[Comment, CommentID], Protocol):
    """Oldest first."""

    async def list_by_card(self, card_id: CardID) -> list[Comment]: ...


class IAttachmentRepository(IRepository[Attachment, AttachmentID], Protocol):
    """Oldest first."""

    async def list_by_card(self, card_id: CardID) -> list[Attachment]: ...
    async def list_by_list(self, list_id: ListID) -> list[Attachment]: ...
    async def list_by_board(self, board_id: BoardID) -> list[Attachment]: ...


class IActivityRepository(IRepository[Activity, ActivityID], Protocol):
    async def list_by_card(self, card_id: CardID, limit: int) -> list[Activity]:
        """Newest first."""
        ...
