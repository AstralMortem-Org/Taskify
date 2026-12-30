import secrets
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from boards.domain.enums import (
    ActivityKind,
    AutomatedAction,
    BoardRight,
    BoardRole,
    CardField,
    CardPriority,
    CardType,
    DevLinkKind,
    DueFilter,
    LinkKind,
    ListCategory,
    PullRequestState,
    SprintStatus,
    Trigger,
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
from boards.domain.keys import key_from_title
from shared.domain import clock
from shared.domain.entities import IDEntity
from users.domain.ids import UserID
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


@dataclass(slots=True, eq=False)  # keep IDEntity's id-based __eq__/__hash__
class Board(IDEntity[BoardID]):
    workspace_id: WorkspaceID
    title: str
    # Prefix of the card keys: ROAD in ROAD-42.
    key: str
    description: str | None
    background: str | None
    owner_id: UserID
    # Open to the whole workspace, or only to those added to the board.
    is_shared: bool = False
    is_public: bool = False
    public_hash: str | None = None
    # Hidden rather than shown, so that fields added later appear by themselves.
    hidden_card_fields: frozenset[CardField] = frozenset()
    # Storage key. Shown instead of the background colour.
    background_image: str | None = None
    members: dict[UserID, BoardRole] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        workspace_id: WorkspaceID,
        owner_id: UserID,
        title: str,
        key: str | None = None,
        description: str | None = None,
        background: str | None = None,
        is_shared: bool = False,
    ) -> Board:
        return cls(
            id=BoardID(),
            workspace_id=workspace_id,
            title=title,
            key=key or key_from_title(title),
            description=description,
            background=background,
            owner_id=owner_id,
            is_shared=is_shared,
        )

    def is_owned_by(self, user_id: UserID) -> bool:
        return self.owner_id == user_id

    def right_of(self, user_id: UserID, role: WorkspaceRole | None) -> BoardRight:
        """``role`` is the user's role in the workspace of the board."""
        rights = [BoardRight.NONE]
        if role is WorkspaceRole.ADMIN:
            rights.append(BoardRight.MANAGE)
        if role is WorkspaceRole.MEMBER:
            if self.is_owned_by(user_id):
                rights.append(BoardRight.MANAGE)
            if self.is_shared:
                rights.append(BoardRight.EDIT)
        if role is WorkspaceRole.VIEWER and (
            self.is_shared or self.is_owned_by(user_id)
        ):
            rights.append(BoardRight.VIEW)
        match self.members.get(user_id):
            case BoardRole.EDITOR:
                rights.append(BoardRight.EDIT)
            case BoardRole.VIEWER:
                rights.append(BoardRight.VIEW)
        return max(rights)

    def move_to_workspace(self, workspace_id: WorkspaceID, owner_id: UserID) -> None:
        self.workspace_id = workspace_id
        self.owner_id = owner_id
        self.members.pop(owner_id, None)
        self.is_shared = False  # the people there have not been asked for yet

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

    def set_member(self, user_id: UserID, role: BoardRole) -> None:
        if not self.is_owned_by(user_id):
            self.members[user_id] = role

    def remove_member(self, user_id: UserID) -> None:
        self.members.pop(user_id, None)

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
    category: ListCategory = ListCategory.TODO
    # How many cards should be here at most. Shown, not enforced.
    card_limit: int | None = None

    @classmethod
    def create(cls, *, board_id: BoardID, title: str, position: int) -> BoardList:
        return cls(id=ListID(), board_id=board_id, title=title, position=position)

    @property
    def is_done(self) -> bool:
        return self.category is ListCategory.DONE

    def edit(
        self, *, title: str, category: ListCategory, card_limit: int | None
    ) -> None:
        self.title = title
        self.category = category
        self.card_limit = card_limit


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
    start_date: date | None
    # Wall-clock time as the user typed it, without a timezone.
    due_date: datetime | None
    is_completed: bool
    label_ids: frozenset[LabelID]
    estimate: int | None  # story points
    parent_id: CardID | None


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
    start_date: date | None = None
    due_date: datetime | None = None
    is_completed: bool = False
    label_ids: frozenset[LabelID] = frozenset()
    estimate: int | None = None
    parent_id: CardID | None = None
    # Without a sprint a card is in the backlog or simply on the board.
    sprint_id: SprintID | None = None
    in_backlog: bool = False
    # Order among the cards of the same sprint, or of the backlog.
    rank: int = 0
    # Off the board, but still there to be found and restored.
    archived_at: datetime | None = None
    # Grows with every edit, so a save based on an outdated copy can be refused.
    version: int = 1

    @classmethod
    def create(
        cls,
        *,
        board_id: BoardID,
        board_list: BoardList,
        number: int,
        title: str,
        position: int,
        description: str = "",
        type: CardType = CardType.TASK,
        parent_id: CardID | None = None,
        sprint_id: SprintID | None = None,
        in_backlog: bool = False,
    ) -> Card:
        return cls(
            id=CardID(),
            board_id=board_id,
            list_id=board_list.id,
            is_completed=board_list.is_done,
            type=type,
            parent_id=parent_id,
            sprint_id=sprint_id,
            in_backlog=in_backlog,
            rank=number,  # after all others, as ranks never exceed the numbers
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

    def move(self, source: BoardList | None, target: BoardList) -> None:
        """Entering a "done" list completes the card, leaving one reopens it."""
        self.list_id = target.id
        was_done = source is not None and source.is_done
        if was_done != target.is_done and self.is_completed != target.is_done:
            self.is_completed = target.is_done
            self.version += 1

    def plan(self, sprint_id: SprintID | None, *, in_backlog: bool = False) -> None:
        self.sprint_id = sprint_id
        self.in_backlog = in_backlog and sprint_id is None

    def archive(self) -> None:
        self.archived_at = clock.now()

    def restore(self, position: int) -> None:
        self.archived_at = None
        self.position = position


@dataclass(slots=True, frozen=True)
class CardFilter:
    """Cards that match one of the values in every field that has any."""

    text: str = ""
    assignee_ids: tuple[UserID, ...] = ()
    label_ids: tuple[LabelID, ...] = ()
    types: tuple[CardType, ...] = ()
    priorities: tuple[CardPriority, ...] = ()
    parent_ids: tuple[CardID, ...] = ()
    due: DueFilter | None = None


@dataclass(slots=True, eq=False)
class SavedView(IDEntity[ViewID]):
    """A named filter everybody on the board can pick."""

    board_id: BoardID
    name: str
    filter: CardFilter

    @classmethod
    def create(cls, *, board_id: BoardID, name: str, filter: CardFilter) -> SavedView:
        return cls(id=ViewID(), board_id=board_id, name=name, filter=filter)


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
class Worklog(IDEntity[WorklogID]):
    """Time somebody has spent on a card."""

    card_id: CardID
    author_id: UserID
    day: date  # when it was done, by the calendar of the author
    minutes: int
    note: str
    created_at: datetime

    @classmethod
    def create(
        cls, *, card_id: CardID, author_id: UserID, day: date, minutes: int, note: str
    ) -> Worklog:
        return cls(
            id=WorklogID(),
            card_id=card_id,
            author_id=author_id,
            day=day,
            minutes=minutes,
            note=note,
            created_at=clock.now(),
        )


@dataclass(slots=True)
class Timer:
    """Measures the work of one person on one card, until it is logged or cleared."""

    card_id: CardID
    user_id: UserID
    seconds: int = 0  # before it was last started
    started_at: datetime | None = None  # None while stopped

    @property
    def elapsed(self) -> int:
        if self.started_at is None:
            return self.seconds
        return self.seconds + int((clock.now() - self.started_at).total_seconds())

    def start(self) -> None:
        self.started_at = self.started_at or clock.now()

    def stop(self) -> None:
        self.seconds = self.elapsed
        self.started_at = None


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


@dataclass(slots=True, eq=False)
class Sprint(IDEntity[SprintID]):
    board_id: BoardID
    name: str
    goal: str = ""
    start_date: date | None = None
    end_date: date | None = None
    status: SprintStatus = SprintStatus.PLANNED
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @classmethod
    def create(cls, *, board_id: BoardID, name: str) -> Sprint:
        return cls(id=SprintID(), board_id=board_id, name=name)

    def edit(
        self, *, name: str, goal: str, start_date: date | None, end_date: date | None
    ) -> None:
        self.name = name
        self.goal = goal
        self.start_date = start_date
        self.end_date = end_date

    def start(self) -> None:
        self.status = SprintStatus.ACTIVE
        self.started_at = clock.now()

    def complete(self) -> None:
        self.status = SprintStatus.COMPLETED
        self.completed_at = clock.now()


@dataclass(slots=True, eq=False)
class CardLink(IDEntity[LinkID]):
    kind: LinkKind
    source_id: CardID
    target_id: CardID

    @classmethod
    def create(
        cls, *, kind: LinkKind, source_id: CardID, target_id: CardID
    ) -> CardLink:
        return cls(id=LinkID(), kind=kind, source_id=source_id, target_id=target_id)


@dataclass(slots=True, eq=False)
class DevLink(IDEntity[DevLinkID]):
    """A pull request or commit that names the card."""

    card_id: CardID
    kind: DevLinkKind
    url: str
    title: str
    state: PullRequestState | None = None  # commits have none


@dataclass(slots=True, eq=False)
class GitHubConnection(IDEntity[GitHubConnectionID]):
    """Its secret is derived from the id, so a new secret means a new connection."""

    board_id: BoardID
    created_by_id: UserID  # what GitHub does is recorded as theirs


@dataclass(slots=True, eq=False)
class Webhook(IDEntity[WebhookID]):
    """Tells an address about everything that happens to the cards of a board."""

    board_id: BoardID
    url: str
    last_sent_at: datetime | None = None
    last_status: int | None = None
    last_error: str | None = None


@dataclass(slots=True, eq=False)
class Automation(IDEntity[AutomationID]):
    board_id: BoardID
    trigger: Trigger
    trigger_list_id: ListID | None  # only of CARD_MOVED
    action: AutomatedAction
    # Id of a list, person or label, or a priority: as the action needs.
    value: str | None

    def reacts_to(self, trigger: Trigger, list_id: ListID | None) -> bool:
        return self.trigger is trigger and self.trigger_list_id in (None, list_id)
