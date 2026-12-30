"""In-memory units of work and repositories.

Mirrors the transactional contract of ``SAUnitOfWork`` without a database:

* entering the context is counted (``entered``);
* ``commit``/``flush``/``rollback`` are counted, not executed;
* leaving the context with an exception triggers a ``rollback`` (matching
  ``SAUnitOfWork.__aexit__``).

Seed data through the repositories' public ``seed`` helper — never touch ``._rows``.
"""

import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from datetime import date, datetime
from types import TracebackType
from typing import Any, Self

from boards.application.ports.uow import IBoardUnitOfWork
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
from boards.domain.enums import CardType, SprintStatus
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
from boards.domain.repository import (
    CardCounts,
    CardTime,
    DayTime,
    Delivery,
    FoundCard,
    IActivityRepository,
    IAttachmentRepository,
    IAutomationRepository,
    IBoardRepository,
    ICardRepository,
    IChecklistRepository,
    ICommentRepository,
    IDevLinkRepository,
    IGitHubConnectionRepository,
    ILabelRepository,
    ILinkRepository,
    IListRepository,
    ISprintRepository,
    ITimerRepository,
    IViewRepository,
    IWatcherRepository,
    IWebhookRepository,
    IWorklogRepository,
)
from notifications.application.ports.notifier import INotifier
from notifications.application.ports.uow import INotificationUnitOfWork
from notifications.domain.entities import Notification
from notifications.domain.ids import NotificationID
from notifications.domain.repository import INotificationRepository
from shared.application.ports.uow import IUnitOfWork
from shared.domain import clock
from shared.domain.entities import IDEntity
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import ApiToken, User
from users.domain.enums import OAuthProvider
from users.domain.ids import ApiTokenID, UserID
from users.domain.repository import IApiTokenRepository, IUserRepository
from users.domain.value_objects import Email
from workspaces.application.exceptions import WorkspaceNotEmpty
from workspaces.application.ports.roles import IWorkspaceRoles
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.domain.entities import Invitation, Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import InvitationID, WorkspaceID
from workspaces.domain.repository import IInvitationRepository, IWorkspaceRepository


class _FakeRepository[TEntity: IDEntity, TID]:
    def __init__(self) -> None:
        self._rows: dict[TID, TEntity] = {}

    def seed(self, *entities: TEntity) -> None:
        for entity in entities:
            self._rows[entity.id] = entity

    async def get(self, id: TID) -> TEntity | None:
        return self._rows.get(id)

    async def add(self, entity: TEntity) -> None:
        self._rows[entity.id] = entity

    async def update(self, entity: TEntity) -> TEntity:
        self._rows[entity.id] = entity
        return entity

    async def delete(self, entity: TEntity) -> None:
        self._rows.pop(entity.id, None)


class FakeUserRepository(_FakeRepository[User, UserID], IUserRepository):
    async def get_by_email(self, email: Email) -> User | None:
        return next((u for u in self._rows.values() if u.email == email), None)

    async def get_by_username(self, username: str) -> User | None:
        return next((u for u in self._rows.values() if u.username == username), None)

    async def get_by_login(self, login: str) -> User | None:
        by_email = (u for u in self._rows.values() if u.email.value == login.lower())
        return next(by_email, None) or await self.get_by_username(login)

    async def get_by_oauth(
        self, provider: OAuthProvider, account_id: str
    ) -> User | None:
        return next(
            (
                u
                for u in self._rows.values()
                if any(a.matches(provider, account_id) for a in u.oauth_accounts)
            ),
            None,
        )

    async def list_by_ids(self, ids: Iterable[UserID]) -> list[User]:
        return [self._rows[id] for id in ids if id in self._rows]

    async def search(self, text: str, *, exclude: UserID, limit: int) -> list[User]:
        found = [
            u
            for u in self._rows.values()
            if u.id != exclude and (text in u.email.value or text in u.username)
        ]
        return found[:limit]


class FakeBoardRepository(_FakeRepository[Board, BoardID], IBoardRepository):
    def __init__(self) -> None:
        super().__init__()
        self._taken: dict[BoardID, int] = {}

    async def take_card_number(self, board_id: BoardID, count: int = 1) -> int:
        first = self._taken.get(board_id, 0) + 1
        self._taken[board_id] = first + count - 1
        return first

    async def lock(self, board_id: BoardID) -> None: ...

    async def get_public(self, public_hash: str) -> Board | None:
        return next(
            (
                b
                for b in self._rows.values()
                if b.is_public and b.public_hash == public_hash
            ),
            None,
        )

    async def list_accessible(
        self, user_id: UserID, roles: Mapping[WorkspaceID, WorkspaceRole]
    ) -> list[Board]:
        return [
            board
            for board in self._rows.values()
            if board.right_of(user_id, roles.get(board.workspace_id))
        ]


class FakeListRepository(_FakeRepository[BoardList, ListID], IListRepository):
    async def list_by_board(self, board_id: BoardID) -> list[BoardList]:
        rows = [item for item in self._rows.values() if item.board_id == board_id]
        return sorted(rows, key=lambda item: item.position)

    async def save_positions(self, lists: Sequence[BoardList]) -> None:
        self.seed(*lists)


class FakeSprintRepository(_FakeRepository[Sprint, SprintID], ISprintRepository):
    async def list_by_board(self, board_id: BoardID) -> list[Sprint]:
        return [row for row in self._rows.values() if row.board_id == board_id]


class FakeLinkRepository(_FakeRepository[CardLink, LinkID], ILinkRepository):
    async def list_by_card(self, card_id: CardID) -> list[CardLink]:
        return [
            row
            for row in self._rows.values()
            if card_id in (row.source_id, row.target_id)
        ]

    async def list_by_board(self, board_id: BoardID) -> list[CardLink]:
        return list(self._rows.values())  # tests link cards of one board only


class FakeCardRepository(_FakeRepository[Card, CardID], ICardRepository):
    def __init__(self, sprints: FakeSprintRepository) -> None:
        super().__init__()
        self._sprints = sprints
        self.counts: dict[CardID, CardCounts] = {}
        self._reminded: dict[CardID, datetime | None] = {}

    async def get(self, id: CardID) -> Card | None:
        # A copy, as from a database: two readers must not share one entity.
        card = self._rows.get(id)
        return replace(card) if card else None

    async def get_locked(self, id: CardID) -> Card | None:
        return await self.get(id)

    async def claim_due(
        self, *, after: datetime, until: datetime, limit: int
    ) -> list[Card]:
        rows = [
            card
            for card in self._rows.values()
            if card.due_date
            and after < card.due_date <= until
            and not card.is_completed
            and not card.archived_at
            and self._reminded.get(card.id) != card.due_date
        ][:limit]
        self._reminded |= {card.id: card.due_date for card in rows}
        return rows

    async def count_details(self, board_id: BoardID) -> dict[CardID, CardCounts]:
        return self.counts

    def _list(
        self, keep: Callable[[Card], bool], order: str = "position"
    ) -> list[Card]:
        rows = [replace(card) for card in self._rows.values() if keep(card)]
        return sorted(rows, key=lambda card: (getattr(card, order), card.number))

    def _is_on_board(self, card: Card) -> bool:
        if card.archived_at:
            return False
        if card.sprint_id is None:
            return not card.in_backlog
        return self._status(card) is SprintStatus.ACTIVE

    def _status(self, card: Card) -> SprintStatus | None:
        sprint = self._sprints._rows.get(card.sprint_id) if card.sprint_id else None
        return sprint.status if sprint else None

    async def list_by_board(self, board_id: BoardID) -> list[Card]:
        return self._list(lambda c: c.board_id == board_id)

    async def list_on_board(self, board_id: BoardID) -> list[Card]:
        return self._list(lambda c: c.board_id == board_id and self._is_on_board(c))

    async def list_on_list(self, list_id: ListID) -> list[Card]:
        return self._list(lambda c: c.list_id == list_id and self._is_on_board(c))

    async def list_by_list(self, list_id: ListID) -> list[Card]:
        return self._list(lambda c: c.list_id == list_id)

    async def list_by_ids(self, ids: Iterable[CardID]) -> list[Card]:
        wanted = set(ids)
        return self._list(lambda c: c.id in wanted)

    async def get_by_number(self, board_id: BoardID, number: int) -> Card | None:
        found = self._list(lambda c: c.board_id == board_id and c.number == number)
        return found[0] if found else None

    async def list_children(self, parent_id: CardID) -> list[Card]:
        return self._list(
            lambda c: c.parent_id == parent_id and not c.archived_at, "number"
        )

    async def list_epics(self, board_id: BoardID) -> list[Card]:
        return self._list(
            lambda c: (
                c.board_id == board_id and c.type is CardType.EPIC and not c.archived_at
            )
        )

    async def list_to_plan(self, board_id: BoardID) -> list[Card]:
        return self._list(
            lambda c: (
                c.board_id == board_id
                and not c.archived_at
                and self._status(c) is not SprintStatus.COMPLETED
            ),
            "rank",
        )

    async def list_planned(
        self, board_id: BoardID, sprint_id: SprintID | None, *, in_backlog: bool = False
    ) -> list[Card]:
        return self._list(
            lambda c: (
                c.board_id == board_id
                and not c.archived_at
                and (c.sprint_id, c.in_backlog) == (sprint_id, in_backlog)
            ),
            "rank",
        )

    async def save_plan(self, cards: Sequence[Card]) -> None:
        self.seed(*cards)

    async def list_archived(self, board_id: BoardID) -> list[Card]:
        return self._list(
            lambda c: c.board_id == board_id and c.archived_at is not None
        )

    async def search(self, *_: Any, **__: Any) -> list[FoundCard]:
        # The rules are SQL; scripts and the browser tests cover them.
        raise NotImplementedError

    async def save_positions(self, cards: Sequence[Card]) -> None:
        self.seed(*cards)


class _FakeTransaction(IUnitOfWork):
    def __init__(self) -> None:
        self.entered = 0
        self.commits = 0
        self.flushes = 0
        self.rollbacks = 0

    async def __aenter__(self) -> Self:
        self.entered += 1
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()

    async def commit(self) -> None:
        self.commits += 1

    async def flush(self) -> None:
        self.flushes += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


class FakeViewRepository(_FakeRepository[SavedView, ViewID], IViewRepository):
    async def list_by_board(self, board_id: BoardID) -> list[SavedView]:
        return [row for row in self._rows.values() if row.board_id == board_id]


class FakeDevLinkRepository(_FakeRepository[DevLink, DevLinkID], IDevLinkRepository):
    async def list_by_card(self, card_id: CardID) -> list[DevLink]:
        return [replace(r) for r in self._rows.values() if r.card_id == card_id][::-1]


class FakeGitHubConnectionRepository(
    _FakeRepository[GitHubConnection, GitHubConnectionID], IGitHubConnectionRepository
):
    async def get_by_board(self, board_id: BoardID) -> GitHubConnection | None:
        rows = (row for row in self._rows.values() if row.board_id == board_id)
        return next(rows, None)


class FakeAutomationRepository(
    _FakeRepository[Automation, AutomationID], IAutomationRepository
):
    async def list_by_board(self, board_id: BoardID) -> list[Automation]:
        return [row for row in self._rows.values() if row.board_id == board_id]


class FakeWebhookRepository(_FakeRepository[Webhook, WebhookID], IWebhookRepository):
    def __init__(self) -> None:
        super().__init__()
        self.waiting: list[Delivery] = []
        self.settled: list[tuple[Delivery, str | None]] = []

    async def list_by_board(self, board_id: BoardID) -> list[Webhook]:
        return [row for row in self._rows.values() if row.board_id == board_id]

    async def enqueue(self, board_id: BoardID, payload: dict[str, Any]) -> None:
        self.waiting += [
            Delivery(uuid.uuid4(), webhook.id, webhook.url, payload, False)
            for webhook in await self.list_by_board(board_id)
        ]

    async def claim(self, limit: int) -> list[Delivery]:
        claimed, self.waiting = self.waiting[:limit], self.waiting[limit:]
        return claimed

    async def settle(
        self, delivery: Delivery, *, status: int | None, error: str | None
    ) -> None:
        self.settled.append((delivery, error))


class FakeWatcherRepository(IWatcherRepository):
    def __init__(self) -> None:
        self._rows: set[tuple[CardID, UserID]] = set()

    async def add(self, card_id: CardID, user_ids: Iterable[UserID]) -> None:
        self._rows |= {(card_id, user_id) for user_id in user_ids}

    async def remove(self, card_id: CardID, user_id: UserID) -> None:
        self._rows.discard((card_id, user_id))

    async def list_by_card(self, card_id: CardID) -> set[UserID]:
        return {user_id for card, user_id in self._rows if card == card_id}


class FakeNotificationRepository(INotificationRepository, INotifier):
    def __init__(self) -> None:
        self.rows: list[Notification] = []
        self._claimed: set[NotificationID] = set()

    async def add(self, notifications: Sequence[Notification]) -> None:
        self.rows.extend(notifications)

    async def list_latest(self, user_id: UserID, limit: int) -> list[Notification]:
        rows = [row for row in self.rows if row.user_id == user_id]
        return sorted(rows, key=lambda row: row.created_at, reverse=True)[:limit]

    async def count_unread(self, user_id: UserID) -> int:
        return sum(row.user_id == user_id and not row.read_at for row in self.rows)

    async def mark_read(
        self, user_id: UserID, ids: Sequence[NotificationID] | None
    ) -> None:
        for row in self.rows:
            if row.user_id == user_id and (ids is None or row.id in ids):
                row.read_at = row.read_at or clock.now()

    async def claim_for_email(
        self, *, created_before: datetime, limit: int
    ) -> list[Notification]:
        rows = [
            row
            for row in self.rows
            if not row.read_at
            and row.id not in self._claimed
            and row.created_at < created_before
        ][:limit]
        self._claimed |= {row.id for row in rows}
        return rows


class FakeNotificationUnitOfWork(_FakeTransaction, INotificationUnitOfWork):
    def __init__(self) -> None:
        super().__init__()
        self._notifications = FakeNotificationRepository()

    @property
    def notifications(self) -> FakeNotificationRepository:
        return self._notifications


class FakeLabelRepository(_FakeRepository[Label, LabelID], ILabelRepository):
    async def list_by_board(self, board_id: BoardID) -> list[Label]:
        return [row for row in self._rows.values() if row.board_id == board_id]


class FakeChecklistRepository(
    _FakeRepository[ChecklistItem, ChecklistItemID], IChecklistRepository
):
    async def list_by_card(self, card_id: CardID) -> list[ChecklistItem]:
        return [row for row in self._rows.values() if row.card_id == card_id]


class FakeCommentRepository(_FakeRepository[Comment, CommentID], ICommentRepository):
    async def list_by_card(self, card_id: CardID) -> list[Comment]:
        return [row for row in self._rows.values() if row.card_id == card_id]


class FakeWorklogRepository(_FakeRepository[Worklog, WorklogID], IWorklogRepository):
    async def list_by_card(self, card_id: CardID) -> list[Worklog]:
        return [row for row in self._rows.values() if row.card_id == card_id]

    async def sum_by_day(
        self,
        workspace_id: WorkspaceID,
        start: date,
        end: date,
        author_id: UserID | None = None,
    ) -> list[DayTime]:
        sums: dict[tuple[UserID, date], int] = {}
        for row in self._rows.values():
            if start <= row.day < end and author_id in (None, row.author_id):
                key = (row.author_id, row.day)
                sums[key] = sums.get(key, 0) + row.minutes
        return [DayTime(*key, minutes) for key, minutes in sums.items()]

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
        return []  # who sees which card is up to the SQL


class FakeTimerRepository(ITimerRepository):
    def __init__(self) -> None:
        self._rows: dict[tuple[CardID, UserID], Timer] = {}

    async def get(self, card_id: CardID, user_id: UserID) -> Timer | None:
        return self._rows.get((card_id, user_id))

    async def save(self, timer: Timer) -> None:
        self._rows[timer.card_id, timer.user_id] = timer

    async def delete(self, card_id: CardID, user_id: UserID) -> None:
        self._rows.pop((card_id, user_id), None)

    async def list_running(self, card_id: CardID) -> list[Timer]:
        return [
            row
            for row in self._rows.values()
            if row.card_id == card_id and row.started_at
        ]

    async def list_by_user(self, user_id: UserID) -> list[Timer]:
        return [row for row in self._rows.values() if row.user_id == user_id]


class FakeAttachmentRepository(
    _FakeRepository[Attachment, AttachmentID], IAttachmentRepository
):
    def __init__(self, cards: FakeCardRepository) -> None:
        super().__init__()
        self._cards = cards

    async def list_by_card(self, card_id: CardID) -> list[Attachment]:
        return [row for row in self._rows.values() if row.card_id == card_id]

    async def list_by_list(self, list_id: ListID) -> list[Attachment]:
        cards = await self._cards.list_by_list(list_id)
        return [row for card in cards for row in await self.list_by_card(card.id)]

    async def list_by_board(self, board_id: BoardID) -> list[Attachment]:
        cards = await self._cards.list_on_board(board_id)
        return [row for card in cards for row in await self.list_by_card(card.id)]


class FakeActivityRepository(
    _FakeRepository[Activity, ActivityID], IActivityRepository
):
    @property
    def recorded(self) -> list[Activity]:
        """Everything recorded, oldest first."""
        return list(self._rows.values())

    async def list_by_card(self, card_id: CardID, limit: int) -> list[Activity]:
        rows = [row for row in self._rows.values() if row.card_id == card_id]
        return rows[::-1][:limit]

    async def list_by_cards(self, card_ids: Iterable[CardID]) -> list[Activity]:
        wanted = set(card_ids)
        return [row for row in self._rows.values() if row.card_id in wanted]

    async def list_by_board(self, board_id: BoardID, since: datetime) -> list[Activity]:
        return [
            row
            for row in self._rows.values()
            if row.board_id == board_id and row.created_at >= since
        ]


class FakeApiTokenRepository(
    _FakeRepository[ApiToken, ApiTokenID], IApiTokenRepository
):
    async def get_by_hash(self, token_hash: str) -> ApiToken | None:
        found = (t for t in self._rows.values() if t.token_hash == token_hash)
        return next(found, None)

    async def list_by_user(self, user_id: UserID) -> list[ApiToken]:
        return [token for token in self._rows.values() if token.user_id == user_id]

    async def delete_by_user(self, user_id: UserID) -> None:
        for token in await self.list_by_user(user_id):
            await self.delete(token)


class FakeUnitOfWork(_FakeTransaction, IUserUnitOfWork):
    def __init__(self) -> None:
        super().__init__()
        self._users = FakeUserRepository()
        self._api_tokens = FakeApiTokenRepository()

    @property
    def users(self) -> FakeUserRepository:
        return self._users

    @property
    def api_tokens(self) -> FakeApiTokenRepository:
        return self._api_tokens


class FakeWorkspaceRepository(
    _FakeRepository[Workspace, WorkspaceID], IWorkspaceRepository
):
    def __init__(self) -> None:
        super().__init__()
        self.with_boards: set[WorkspaceID] = set()

    async def get_locked(self, id: WorkspaceID) -> Workspace | None:
        return await self.get(id)

    async def list_for_user(self, user_id: UserID) -> list[Workspace]:
        return [row for row in self._rows.values() if user_id in row.roles]

    async def delete(self, entity: Workspace) -> None:
        if entity.id in self.with_boards:
            raise WorkspaceNotEmpty()
        await super().delete(entity)


class FakeInvitationRepository(
    _FakeRepository[Invitation, InvitationID], IInvitationRepository
):
    async def get_by_token_hash_locked(self, token_hash: str) -> Invitation | None:
        rows = (row for row in self._rows.values() if row.token_hash == token_hash)
        return next(rows, None)

    async def list_open(self, workspace_id: WorkspaceID) -> list[Invitation]:
        return [
            row
            for row in self._rows.values()
            if row.workspace_id == workspace_id and row.is_open
        ]

    async def delete_open_for(self, workspace_id: WorkspaceID, email: Email) -> None:
        for row in await self.list_open(workspace_id):
            if row.email == email:
                await self.delete(row)


class FakeWorkspaceUnitOfWork(_FakeTransaction, IWorkspaceUnitOfWork):
    def __init__(self) -> None:
        super().__init__()
        self._workspaces = FakeWorkspaceRepository()
        self._invitations = FakeInvitationRepository()

    @property
    def workspaces(self) -> FakeWorkspaceRepository:
        return self._workspaces

    @property
    def invitations(self) -> FakeInvitationRepository:
        return self._invitations


class FakeWorkspaceRoles(IWorkspaceRoles):
    """Reads what a test has put into the fake workspaces."""

    def __init__(self, workspaces: FakeWorkspaceRepository) -> None:
        self._workspaces = workspaces

    async def get(
        self, workspace_id: WorkspaceID, user_id: UserID
    ) -> WorkspaceRole | None:
        return (await self.list_members(workspace_id)).get(user_id)

    async def list_members(
        self, workspace_id: WorkspaceID
    ) -> dict[UserID, WorkspaceRole]:
        workspace = await self._workspaces.get(workspace_id)
        return dict(workspace.roles) if workspace else {}

    async def list_for_user(self, user_id: UserID) -> dict[WorkspaceID, WorkspaceRole]:
        rows = await self._workspaces.list_for_user(user_id)
        return {row.id: row.roles[user_id] for row in rows}


class FakeBoardUnitOfWork(_FakeTransaction, IBoardUnitOfWork):
    def __init__(self, workspaces: FakeWorkspaceRepository) -> None:
        super().__init__()
        self._workspace_roles = FakeWorkspaceRoles(workspaces)
        self._boards = FakeBoardRepository()
        self._lists = FakeListRepository()
        self._sprints = FakeSprintRepository()
        self._links = FakeLinkRepository()
        self._cards = FakeCardRepository(self._sprints)
        self._labels = FakeLabelRepository()
        self._dev_links = FakeDevLinkRepository()
        self._github = FakeGitHubConnectionRepository()
        self._automations = FakeAutomationRepository()
        self._webhooks = FakeWebhookRepository()
        self._views = FakeViewRepository()
        self._watchers = FakeWatcherRepository()
        self._notifier = FakeNotificationRepository()
        self.announced: set[str] = set()
        self._checklist = FakeChecklistRepository()
        self._comments = FakeCommentRepository()
        self._worklogs = FakeWorklogRepository()
        self._timers = FakeTimerRepository()
        self._attachments = FakeAttachmentRepository(self._cards)
        self._activities = FakeActivityRepository()

    @property
    def boards(self) -> FakeBoardRepository:
        return self._boards

    @property
    def lists(self) -> FakeListRepository:
        return self._lists

    @property
    def cards(self) -> FakeCardRepository:
        return self._cards

    @property
    def sprints(self) -> FakeSprintRepository:
        return self._sprints

    @property
    def links(self) -> FakeLinkRepository:
        return self._links

    @property
    def dev_links(self) -> FakeDevLinkRepository:
        return self._dev_links

    @property
    def github(self) -> FakeGitHubConnectionRepository:
        return self._github

    @property
    def automations(self) -> FakeAutomationRepository:
        return self._automations

    @property
    def webhooks(self) -> FakeWebhookRepository:
        return self._webhooks

    @property
    def views(self) -> FakeViewRepository:
        return self._views

    @property
    def watchers(self) -> FakeWatcherRepository:
        return self._watchers

    @property
    def notifier(self) -> FakeNotificationRepository:
        return self._notifier

    def announce(self, *topics: str) -> None:
        self.announced.update(topics)

    @property
    def labels(self) -> FakeLabelRepository:
        return self._labels

    @property
    def checklist(self) -> FakeChecklistRepository:
        return self._checklist

    @property
    def comments(self) -> FakeCommentRepository:
        return self._comments

    @property
    def worklogs(self) -> FakeWorklogRepository:
        return self._worklogs

    @property
    def timers(self) -> FakeTimerRepository:
        return self._timers

    @property
    def attachments(self) -> FakeAttachmentRepository:
        return self._attachments

    @property
    def activities(self) -> FakeActivityRepository:
        return self._activities

    @property
    def workspace_roles(self) -> FakeWorkspaceRoles:
        return self._workspace_roles
