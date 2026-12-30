from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from boards.domain.entities import (
    Activity,
    Attachment,
    Automation,
    Board,
    BoardList,
    Card,
    CardFilter,
    ChecklistItem,
    Comment,
    Label,
    SavedView,
    Sprint,
    Webhook,
    Worklog,
)
from boards.domain.enums import (
    ActivityKind,
    AutomatedAction,
    BoardRight,
    BoardRole,
    CardField,
    CardPriority,
    CardType,
    DevLinkKind,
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
    GitHubConnectionID,
    LabelID,
    LinkID,
    ListID,
    SprintID,
    ViewID,
    WebhookID,
    WorklogID,
)
from boards.domain.reports import Totals
from boards.domain.repository import CardCounts, CardTime, DayTime, FoundCard
from shared.application.queries import Query, QueryResultDTO
from users.application.queries import UserSummaryResultDTO
from users.domain.ids import UserID
from workspaces.domain.ids import WorkspaceID


@dataclass(slots=True, frozen=True)
class ListBoardsQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class GetBoardQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class GetBackgroundUrlQuery(Query):
    name: str


@dataclass(slots=True, frozen=True)
class GetPublicBoardQuery(Query):
    public_hash: str


@dataclass(slots=True, frozen=True)
class GetEventTopicsQuery(Query):
    user_id: UserID
    board_id: BoardID | None


@dataclass(slots=True, frozen=True)
class GetCardQuery(Query):
    user_id: UserID
    card_id: CardID


@dataclass(slots=True, frozen=True)
class GetAttachmentUrlQuery(Query):
    user_id: UserID
    attachment_id: AttachmentID


@dataclass(slots=True, frozen=True)
class BoardResultDTO(QueryResultDTO):
    id: BoardID
    title: str
    key: str
    description: str | None
    background: str | None
    owner_id: UserID
    workspace_id: WorkspaceID
    is_shared: bool
    is_public: bool
    public_hash: str | None
    hidden_card_fields: frozenset[CardField]
    background_image: str | None

    @classmethod
    def from_entity(cls, board: Board) -> BoardResultDTO:
        return cls(
            id=board.id,
            title=board.title,
            key=board.key,
            description=board.description,
            background=board.background,
            owner_id=board.owner_id,
            workspace_id=board.workspace_id,
            is_shared=board.is_shared,
            is_public=board.is_public,
            public_hash=board.public_hash if board.is_public else None,
            hidden_card_fields=board.hidden_card_fields,
            background_image=board.background_image,
        )


@dataclass(slots=True, frozen=True)
class LabelResultDTO(QueryResultDTO):
    id: LabelID
    name: str
    color: str

    @classmethod
    def from_entity(cls, label: Label) -> LabelResultDTO:
        return cls(id=label.id, name=label.name, color=label.color)


@dataclass(slots=True, frozen=True)
class CardResultDTO(QueryResultDTO):
    id: CardID
    list_id: ListID
    number: int
    type: CardType
    priority: CardPriority
    label_ids: list[LabelID]
    version: int
    counts: CardCounts | None  # None: not loaded
    title: str
    description: str
    position: int
    assigned_to_id: UserID | None
    start_date: date | None
    due_date: datetime | None
    is_completed: bool
    is_archived: bool
    estimate: int | None
    parent_id: CardID | None
    sprint_id: SprintID | None
    in_backlog: bool

    @classmethod
    def from_entity(cls, card: Card, counts: CardCounts | None = None) -> CardResultDTO:
        return cls(
            id=card.id,
            list_id=card.list_id,
            number=card.number,
            type=card.type,
            priority=card.priority,
            label_ids=sorted(card.label_ids, key=str),
            version=card.version,
            counts=counts,
            title=card.title,
            description=card.description,
            position=card.position,
            assigned_to_id=card.assigned_to_id,
            start_date=card.start_date,
            due_date=card.due_date,
            is_completed=card.is_completed,
            is_archived=card.archived_at is not None,
            estimate=card.estimate,
            parent_id=card.parent_id,
            sprint_id=card.sprint_id,
            in_backlog=card.in_backlog,
        )


@dataclass(slots=True, frozen=True)
class CardBriefResultDTO(QueryResultDTO):
    """What other cards show of a card."""

    id: CardID
    number: int
    title: str
    type: CardType
    is_completed: bool

    @classmethod
    def from_entity(cls, card: Card) -> CardBriefResultDTO:
        return cls(
            id=card.id,
            number=card.number,
            title=card.title,
            type=card.type,
            is_completed=card.is_completed,
        )


@dataclass(slots=True, frozen=True)
class CardLinkResultDTO(QueryResultDTO):
    id: LinkID
    kind: LinkKind
    is_source: bool  # the card this is shown on
    card: CardBriefResultDTO  # the one at the other end


@dataclass(slots=True, frozen=True)
class SprintResultDTO(QueryResultDTO):
    id: SprintID
    name: str
    goal: str
    start_date: date | None
    end_date: date | None
    status: SprintStatus

    @classmethod
    def from_entity(cls, sprint: Sprint) -> SprintResultDTO:
        return cls(
            id=sprint.id,
            name=sprint.name,
            goal=sprint.goal,
            start_date=sprint.start_date,
            end_date=sprint.end_date,
            status=sprint.status,
        )


@dataclass(slots=True, frozen=True)
class ListResultDTO(QueryResultDTO):
    id: ListID
    board_id: BoardID
    title: str
    position: int
    category: ListCategory
    card_limit: int | None
    cards: list[CardResultDTO]

    @classmethod
    def from_entity(
        cls,
        board_list: BoardList,
        cards: Sequence[Card] = (),
        counts: Mapping[CardID, CardCounts] | None = None,
    ) -> ListResultDTO:
        return cls(
            id=board_list.id,
            board_id=board_list.board_id,
            title=board_list.title,
            position=board_list.position,
            category=board_list.category,
            card_limit=board_list.card_limit,
            cards=[
                CardResultDTO.from_entity(
                    card, None if counts is None else counts.get(card.id, CardCounts())
                )
                for card in cards
                if card.list_id == board_list.id
            ],
        )


@dataclass(slots=True, frozen=True)
class ListedBoardResultDTO(QueryResultDTO):
    board: BoardResultDTO
    right: BoardRight  # of the user who asked


@dataclass(slots=True, frozen=True)
class BoardPersonResultDTO(QueryResultDTO):
    person: UserSummaryResultDTO
    right: BoardRight
    role: BoardRole | None  # None: here through the workspace


@dataclass(slots=True, frozen=True)
class BoardDetailResultDTO(QueryResultDTO):
    board: BoardResultDTO
    lists: list[ListResultDTO]
    labels: list[LabelResultDTO]
    right: BoardRight  # of the user who asked
    people: list[BoardPersonResultDTO]
    views: list[ViewResultDTO]
    sprints: list[SprintResultDTO]  # completed ones left out
    epics: list[CardBriefResultDTO]


@dataclass(slots=True, frozen=True)
class PublicBoardResultDTO(QueryResultDTO):
    """No owner, members or assignees: anybody with the link can read it."""

    board: BoardResultDTO
    lists: list[ListResultDTO]
    labels: list[LabelResultDTO]


@dataclass(slots=True, frozen=True)
class ChecklistItemResultDTO(QueryResultDTO):
    id: ChecklistItemID
    title: str
    is_done: bool

    @classmethod
    def from_entity(cls, entity: ChecklistItem) -> ChecklistItemResultDTO:
        return cls(
            id=entity.id,
            title=entity.title,
            is_done=entity.is_done,
        )


@dataclass(slots=True, frozen=True)
class CommentResultDTO(QueryResultDTO):
    id: CommentID
    author_id: UserID
    body: str
    created_at: datetime
    edited_at: datetime | None

    @classmethod
    def from_entity(cls, entity: Comment) -> CommentResultDTO:
        return cls(
            id=entity.id,
            author_id=entity.author_id,
            body=entity.body,
            created_at=entity.created_at,
            edited_at=entity.edited_at,
        )


@dataclass(slots=True, frozen=True)
class WorklogResultDTO(QueryResultDTO):
    id: WorklogID
    author_id: UserID
    day: date
    minutes: int
    note: str
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: Worklog) -> WorklogResultDTO:
        return cls(
            id=entity.id,
            author_id=entity.author_id,
            day=entity.day,
            minutes=entity.minutes,
            note=entity.note,
            created_at=entity.created_at,
        )


@dataclass(slots=True, frozen=True)
class ListTimersQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class TimerResultDTO(QueryResultDTO):
    card_id: CardID
    card_number: int
    card_title: str
    board_id: BoardID
    board_key: str
    seconds: int  # until now
    is_running: bool
    is_completed: bool  # the card


@dataclass(slots=True, frozen=True)
class GetTimeReportQuery(Query):
    user_id: UserID
    workspace_id: WorkspaceID
    start: date
    days: int
    member_id: UserID | None  # whose cards to list; None for the user


@dataclass(slots=True, frozen=True)
class TimeReportResultDTO(QueryResultDTO):
    shows_others: bool
    people: list[UserSummaryResultDTO]
    days: list[DayTime]
    cards: list[CardTime]


@dataclass(slots=True, frozen=True)
class AttachmentResultDTO(QueryResultDTO):
    id: AttachmentID
    uploaded_by_id: UserID
    filename: str
    content_type: str
    size: int
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: Attachment) -> AttachmentResultDTO:
        return cls(
            id=entity.id,
            uploaded_by_id=entity.uploaded_by_id,
            filename=entity.filename,
            content_type=entity.content_type,
            size=entity.size,
            created_at=entity.created_at,
        )


@dataclass(slots=True, frozen=True)
class ActivityResultDTO(QueryResultDTO):
    id: ActivityID
    actor_id: UserID
    kind: ActivityKind
    data: dict[str, Any]
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: Activity) -> ActivityResultDTO:
        return cls(
            id=entity.id,
            actor_id=entity.actor_id,
            kind=entity.kind,
            data=entity.data,
            created_at=entity.created_at,
        )


@dataclass(slots=True, frozen=True)
class CardDetailResultDTO(QueryResultDTO):
    card: CardResultDTO
    checklist: list[ChecklistItemResultDTO]
    comments: list[CommentResultDTO]
    worklogs: list[WorklogResultDTO]
    attachments: list[AttachmentResultDTO]
    activity: list[ActivityResultDTO]
    is_watching: bool  # the user who asked
    parent: CardBriefResultDTO | None
    children: list[CardBriefResultDTO]
    links: list[CardLinkResultDTO]
    development: list[DevLinkResultDTO]
    # Everybody named above, including people who have left the board.
    people: list[UserSummaryResultDTO]


@dataclass(slots=True, frozen=True)
class ViewResultDTO(QueryResultDTO):
    id: ViewID
    name: str
    filter: CardFilter

    @classmethod
    def from_entity(cls, view: SavedView) -> ViewResultDTO:
        return cls(id=view.id, name=view.name, filter=view.filter)


@dataclass(slots=True, frozen=True)
class ListArchivedCardsQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class SearchCardsQuery(Query):
    user_id: UserID
    text: str
    my_open: bool  # only open ones assigned to the user
    limit: int


@dataclass(slots=True, frozen=True)
class FoundCardResultDTO(QueryResultDTO):
    card: CardResultDTO
    board_id: BoardID
    board_title: str
    board_key: str
    list_title: str

    @classmethod
    def from_found(cls, found: FoundCard) -> FoundCardResultDTO:
        return cls(
            card=CardResultDTO.from_entity(found.card),
            board_id=found.card.board_id,
            board_title=found.board_title,
            board_key=found.board_key,
            list_title=found.list_title,
        )


@dataclass(slots=True, frozen=True)
class ListCardsToPlanQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class GetCardByNumberQuery(Query):
    user_id: UserID
    board_id: BoardID
    number: int


@dataclass(slots=True, frozen=True)
class GetBurndownQuery(Query):
    user_id: UserID
    sprint_id: SprintID
    timezone: ZoneInfo  # tells where a day ends


@dataclass(slots=True, frozen=True)
class BurndownPointResultDTO(QueryResultDTO):
    moment: datetime
    totals: Totals


@dataclass(slots=True, frozen=True)
class BurndownResultDTO(QueryResultDTO):
    ends_at: datetime | None  # as planned
    # The start of the sprint, then the end of every day so far.
    points: list[BurndownPointResultDTO]


@dataclass(slots=True, frozen=True)
class GetVelocityQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class SprintVelocityResultDTO(QueryResultDTO):
    sprint: SprintResultDTO
    at_start: Totals
    at_end: Totals


@dataclass(slots=True, frozen=True)
class GetCycleTimeQuery(Query):
    user_id: UserID
    board_id: BoardID
    days: int


@dataclass(slots=True, frozen=True)
class CardCycleResultDTO(QueryResultDTO):
    card: CardBriefResultDTO
    started_at: datetime
    completed_at: datetime


@dataclass(slots=True, frozen=True)
class DevLinkResultDTO(QueryResultDTO):
    kind: DevLinkKind
    url: str
    title: str
    state: PullRequestState | None


@dataclass(slots=True, frozen=True)
class AutomationResultDTO(QueryResultDTO):
    id: AutomationID
    trigger: Trigger
    trigger_list_id: ListID | None
    action: AutomatedAction
    value: str | None

    @classmethod
    def from_entity(cls, entity: Automation) -> AutomationResultDTO:
        return cls(
            id=entity.id,
            trigger=entity.trigger,
            trigger_list_id=entity.trigger_list_id,
            action=entity.action,
            value=entity.value,
        )


@dataclass(slots=True, frozen=True)
class WebhookResultDTO(QueryResultDTO):
    id: WebhookID
    url: str
    last_sent_at: datetime | None
    last_error: str | None
    secret: str | None = None  # told only when it is made

    @classmethod
    def from_entity(
        cls, entity: Webhook, secret: str | None = None
    ) -> WebhookResultDTO:
        return cls(
            id=entity.id,
            url=entity.url,
            last_sent_at=entity.last_sent_at,
            last_error=entity.last_error,
            secret=secret,
        )


@dataclass(slots=True, frozen=True)
class GitHubConnectionResultDTO(QueryResultDTO):
    id: GitHubConnectionID
    secret: str | None = None  # told only when it is made


@dataclass(slots=True, frozen=True)
class GetIntegrationsQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class IntegrationsResultDTO(QueryResultDTO):
    automations: list[AutomationResultDTO]
    webhooks: list[WebhookResultDTO]
    github: GitHubConnectionResultDTO | None
