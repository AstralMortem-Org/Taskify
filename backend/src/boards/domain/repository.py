import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol

from boards.domain.entities import (
    Activity,
    Attachment,
    Automation,
    Board,
    BoardList,
    Card,
    CardLink,
    ChecklistItem,
    Comment,
    DevLink,
    GitHubConnection,
    Label,
    SavedView,
    Sprint,
    Timer,
    Webhook,
    Worklog,
)
from boards.domain.ids import (
    ActivityID,
    AttachmentID,
    AutomationID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    DevLinkID,
    GitHubConnectionID,
    LabelID,
    LinkID,
    ListID,
    SprintID,
    ViewID,
    WebhookID,
    WorklogID,
)
from shared.domain.repository import IRepository
from users.domain.ids import UserID
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


class IBoardRepository(IRepository[Board, BoardID], Protocol):
    async def take_card_number(self, board_id: BoardID, count: int = 1) -> int:
        """Reserves that many numbers and returns the first; concurrent callers get
        different ones."""
        ...

    async def lock(self, board_id: BoardID) -> None:
        """Until the commit, for rules about more than one row of a board."""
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
    subtasks_total: int = 0  # of an epic: all cards in it
    subtasks_done: int = 0
    blocked_by: int = 0  # open cards


class ICardRepository(IRepository[Card, CardID], Protocol):
    """Cards come back ordered by position, without archived ones unless named so.

    "On" a board or list means what the board shows: cards of the active sprint and
    those that are in no sprint nor in the backlog.
    """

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

    async def list_by_board(self, board_id: BoardID) -> list[Card]:
        """All of them, wherever they are planned and archived ones too."""
        ...

    async def list_on_board(self, board_id: BoardID) -> list[Card]: ...
    async def list_on_list(self, list_id: ListID) -> list[Card]: ...
    async def list_by_list(self, list_id: ListID) -> list[Card]:
        """All of them, wherever they are planned and archived ones too."""
        ...

    async def list_by_ids(self, ids: Iterable[CardID]) -> list[Card]:
        """Archived ones too."""
        ...

    async def get_by_number(self, board_id: BoardID, number: int) -> Card | None: ...
    async def list_children(self, parent_id: CardID) -> list[Card]: ...
    async def list_epics(self, board_id: BoardID) -> list[Card]: ...
    async def list_to_plan(self, board_id: BoardID) -> list[Card]:
        """By rank; everything but the cards of completed sprints."""
        ...

    async def list_planned(
        self, board_id: BoardID, sprint_id: SprintID | None, *, in_backlog: bool = False
    ) -> list[Card]:
        """By rank; those of one sprint, of the backlog, or in neither."""
        ...

    async def save_plan(self, cards: Sequence[Card]) -> None:
        """Persists the sprint, the backlog flag and the rank of every card."""
        ...

    async def list_archived(self, board_id: BoardID) -> list[Card]:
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


class ISprintRepository(IRepository[Sprint, SprintID], Protocol):
    async def list_by_board(self, board_id: BoardID) -> list[Sprint]:
        """Oldest first, as they are in the database now."""
        ...


class ILinkRepository(IRepository[CardLink, LinkID], Protocol):
    async def list_by_card(self, card_id: CardID) -> list[CardLink]:
        """From it and to it."""
        ...

    async def list_by_board(self, board_id: BoardID) -> list[CardLink]: ...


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


@dataclass(slots=True, frozen=True)
class DayTime:
    author_id: UserID
    day: date
    minutes: int


@dataclass(slots=True, frozen=True)
class CardTime:
    board_id: BoardID
    board_key: str
    card_number: int
    card_title: str
    minutes: int


class IWorklogRepository(IRepository[Worklog, WorklogID], Protocol):
    """Oldest first."""

    async def list_by_card(self, card_id: CardID) -> list[Worklog]: ...
    async def sum_by_day(
        self,
        workspace_id: WorkspaceID,
        start: date,
        end: date,
        author_id: UserID | None = None,
    ) -> list[DayTime]:
        """From ``start`` until before ``end``; of everybody without an author."""
        ...

    async def sum_by_card(
        self,
        workspace_id: WorkspaceID,
        start: date,
        end: date,
        author_id: UserID,
        *,
        seen_by: UserID,
        roles: Mapping[WorkspaceID, WorkspaceRole],
        limit: int,
    ) -> list[CardTime]:
        """The most time first, without cards on boards ``seen_by`` cannot open."""
        ...


class ITimerRepository(Protocol):
    async def get(self, card_id: CardID, user_id: UserID) -> Timer | None: ...
    async def save(self, timer: Timer) -> None: ...
    async def delete(self, card_id: CardID, user_id: UserID) -> None: ...
    async def list_running(self, card_id: CardID) -> list[Timer]: ...
    async def list_by_user(self, user_id: UserID) -> list[Timer]:
        """Oldest first."""
        ...


class IAttachmentRepository(IRepository[Attachment, AttachmentID], Protocol):
    """Oldest first."""

    async def list_by_card(self, card_id: CardID) -> list[Attachment]: ...
    async def list_by_list(self, list_id: ListID) -> list[Attachment]: ...
    async def list_by_board(self, board_id: BoardID) -> list[Attachment]: ...


class IActivityRepository(IRepository[Activity, ActivityID], Protocol):
    async def list_by_card(self, card_id: CardID, limit: int) -> list[Activity]:
        """Newest first."""
        ...

    async def list_by_cards(self, card_ids: Iterable[CardID]) -> list[Activity]:
        """Oldest first."""
        ...

    async def list_by_board(self, board_id: BoardID, since: datetime) -> list[Activity]:
        """Oldest first, those of deleted cards too."""
        ...


class IDevLinkRepository(IRepository[DevLink, DevLinkID], Protocol):
    """Newest first."""

    async def list_by_card(self, card_id: CardID) -> list[DevLink]: ...


class IGitHubConnectionRepository(
    IRepository[GitHubConnection, GitHubConnectionID], Protocol
):
    async def get_by_board(self, board_id: BoardID) -> GitHubConnection | None: ...


class IAutomationRepository(IRepository[Automation, AutomationID], Protocol):
    """Oldest first, which is the order they run in."""

    async def list_by_board(self, board_id: BoardID) -> list[Automation]: ...


@dataclass(slots=True, frozen=True)
class Delivery:
    id: uuid.UUID
    webhook_id: WebhookID
    url: str
    payload: dict[str, Any]
    is_last_try: bool


class IWebhookRepository(IRepository[Webhook, WebhookID], Protocol):
    async def list_by_board(self, board_id: BoardID) -> list[Webhook]: ...
    async def enqueue(self, board_id: BoardID, payload: dict[str, Any]) -> None:
        """For every webhook of the board, sent once this is committed."""
        ...

    async def claim(self, limit: int) -> list[Delivery]:
        """Those due. Each comes back later by itself unless settle() ends it."""
        ...

    async def settle(
        self, delivery: Delivery, *, status: int | None, error: str | None
    ) -> None:
        """Without an error it is done; the last failed try gives up."""
        ...
