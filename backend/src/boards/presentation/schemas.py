import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal, Self, cast

from pydantic import Field, HttpUrl, NaiveDatetime, StringConstraints, model_validator

from boards.application.commands import (
    AddAutomationCommand,
    AddChecklistItemCommand,
    AddCommentCommand,
    AddMemberCommand,
    AddWebhookCommand,
    CreateBoardCommand,
    CreateCardCommand,
    CreateLabelCommand,
    CreateListCommand,
    EditBoardCommand,
    EditCardCommand,
    EditChecklistItemCommand,
    EditCommentCommand,
    EditLabelCommand,
    EditListCommand,
    EditSprintCommand,
    LinkCardsCommand,
    LogWorkCommand,
    MoveBoardCommand,
    MoveCardCommand,
    MoveListCommand,
    PlanCardCommand,
    SaveViewCommand,
    SetBoardVisibilityCommand,
    SetCardLookCommand,
)
from boards.application.queries import (
    ActivityResultDTO,
    AttachmentResultDTO,
    AutomationResultDTO,
    BoardDetailResultDTO,
    BoardPersonResultDTO,
    BoardResultDTO,
    BurndownResultDTO,
    CardBriefResultDTO,
    CardCycleResultDTO,
    CardDetailResultDTO,
    CardLinkResultDTO,
    CardResultDTO,
    ChecklistItemResultDTO,
    CommentResultDTO,
    DevLinkResultDTO,
    FoundCardResultDTO,
    GitHubConnectionResultDTO,
    IntegrationsResultDTO,
    LabelResultDTO,
    ListedBoardResultDTO,
    ListResultDTO,
    PublicBoardResultDTO,
    SprintResultDTO,
    SprintVelocityResultDTO,
    TimeReportResultDTO,
    TimerResultDTO,
    ViewResultDTO,
    WebhookResultDTO,
    WorklogResultDTO,
)
from boards.domain.entities import CardFields, CardFilter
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
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    ListID,
    SprintID,
)
from boards.domain.reports import Totals
from shared.domain import clock
from shared.domain.storage import MediaKey
from shared.presentation.http.schemas import Schema
from users.domain.ids import UserID
from users.presentation.schemas import UserSummaryResponse
from workspaces.domain.ids import WorkspaceID

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
BoardKey = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_upper=True, pattern=r"^[^\W\d_][^\W_]{1,9}$"
    ),
]
CommentBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]


def background_url(key: str | None) -> str | None:
    """A stable path: it redirects to a fresh storage link."""
    return key and f"/api/v1/boards/backgrounds/{MediaKey(key).filename}"


class BoardRequest(Schema):
    """The whole editable state: a null description or background clears it.

    Without a key a new board gets one from its title, an existing one keeps its own.
    """

    title: Title
    key: BoardKey | None = None
    description: str | None = None
    background: HexColor | None = None

    def to_edit_dto(self, user_id: UserID, board_id: uuid.UUID) -> EditBoardCommand:
        return EditBoardCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            title=self.title,
            key=self.key,
            description=self.description,
            background=self.background,
        )


class CreateBoardRequest(BoardRequest):
    workspace_id: uuid.UUID | None = None
    is_shared: bool = False

    def to_create_dto(self, user_id: UserID) -> CreateBoardCommand:
        return CreateBoardCommand(
            user_id=user_id,
            workspace_id=WorkspaceID(self.workspace_id) if self.workspace_id else None,
            is_shared=self.is_shared,
            title=self.title,
            key=self.key,
            description=self.description,
            background=self.background,
        )


class MoveBoardRequest(Schema):
    workspace_id: uuid.UUID

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> MoveBoardCommand:
        return MoveBoardCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            workspace_id=WorkspaceID(self.workspace_id),
        )


class BoardMemberRequest(Schema):
    role: BoardRole = BoardRole.EDITOR

    def to_dto(
        self, user_id: UserID, board_id: uuid.UUID, member_id: uuid.UUID
    ) -> AddMemberCommand:
        return AddMemberCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            member_id=UserID(member_id),
            role=self.role,
        )


class BoardVisibilityRequest(Schema):
    is_public: bool
    is_shared: bool

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> SetBoardVisibilityCommand:
        return SetBoardVisibilityCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            is_public=self.is_public,
            is_shared=self.is_shared,
        )


class CardLookRequest(Schema):
    hidden_fields: set[CardField]

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> SetCardLookCommand:
        return SetCardLookCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            hidden_fields=frozenset(self.hidden_fields),
        )


class ListRequest(Schema):
    title: Title

    def to_create_dto(self, user_id: UserID, board_id: uuid.UUID) -> CreateListCommand:
        return CreateListCommand(
            user_id=user_id, board_id=BoardID(board_id), title=self.title
        )


class EditListRequest(Schema):
    """The whole editable state: a null limit removes it."""

    title: Title
    category: ListCategory
    card_limit: Annotated[int, Field(ge=1, le=999)] | None

    def to_dto(self, user_id: UserID, list_id: uuid.UUID) -> EditListCommand:
        return EditListCommand(
            user_id=user_id,
            list_id=ListID(list_id),
            title=self.title,
            category=self.category,
            card_limit=self.card_limit,
        )


class MoveListRequest(Schema):
    position: int = Field(ge=0)

    def to_dto(self, user_id: UserID, list_id: uuid.UUID) -> MoveListCommand:
        return MoveListCommand(
            user_id=user_id, list_id=ListID(list_id), position=self.position
        )


class CreateCardRequest(Schema):
    title: Title
    description: str = ""
    type: CardType = CardType.TASK
    parent_id: uuid.UUID | None = None
    # Neither: into the active sprint if there is one, otherwise onto the board.
    sprint_id: uuid.UUID | None = None
    in_backlog: bool = False

    def to_dto(self, user_id: UserID, list_id: uuid.UUID) -> CreateCardCommand:
        return CreateCardCommand(
            user_id=user_id,
            list_id=ListID(list_id),
            title=self.title,
            description=self.description,
            type=self.type,
            parent_id=CardID(self.parent_id) if self.parent_id else None,
            sprint_id=SprintID(self.sprint_id) if self.sprint_id else None,
            in_backlog=self.in_backlog,
        )


class EditCardRequest(Schema):
    """The whole editable state: a null assignee or due date clears it."""

    version: int
    title: Title
    description: str
    type: CardType
    priority: CardPriority
    assigned_to_id: uuid.UUID | None
    start_date: date | None
    due_date: NaiveDatetime | None
    is_completed: bool
    label_ids: list[uuid.UUID]
    estimate: Annotated[int, Field(ge=0, le=999)] | None
    parent_id: uuid.UUID | None

    @model_validator(mode="after")
    def _due_after_start(self) -> Self:
        if self.start_date and self.due_date and self.due_date.date() < self.start_date:
            raise ValueError("The card is due before it starts")
        return self

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> EditCardCommand:
        return EditCardCommand(
            user_id=user_id,
            card_id=CardID(card_id),
            version=self.version,
            fields=CardFields(
                title=self.title,
                description=self.description,
                type=self.type,
                priority=self.priority,
                assigned_to_id=(
                    UserID(self.assigned_to_id) if self.assigned_to_id else None
                ),
                start_date=self.start_date,
                due_date=self.due_date,
                is_completed=self.is_completed,
                label_ids=frozenset(LabelID(id) for id in self.label_ids),
                estimate=self.estimate,
                parent_id=CardID(self.parent_id) if self.parent_id else None,
            ),
        )


class LabelRequest(Schema):
    name: Title
    color: HexColor

    def to_create_dto(self, user_id: UserID, board_id: uuid.UUID) -> CreateLabelCommand:
        return CreateLabelCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            name=self.name,
            color=self.color,
        )

    def to_edit_dto(self, user_id: UserID, label_id: uuid.UUID) -> EditLabelCommand:
        return EditLabelCommand(
            user_id=user_id,
            label_id=LabelID(label_id),
            name=self.name,
            color=self.color,
        )


class AddChecklistItemRequest(Schema):
    title: Title

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> AddChecklistItemCommand:
        return AddChecklistItemCommand(
            user_id=user_id, card_id=CardID(card_id), title=self.title
        )


class EditChecklistItemRequest(Schema):
    title: Title
    is_done: bool

    def to_dto(self, user_id: UserID, item_id: uuid.UUID) -> EditChecklistItemCommand:
        return EditChecklistItemCommand(
            user_id=user_id,
            item_id=ChecklistItemID(item_id),
            title=self.title,
            is_done=self.is_done,
        )


class CommentRequest(Schema):
    body: CommentBody

    def to_create_dto(self, user_id: UserID, card_id: uuid.UUID) -> AddCommentCommand:
        return AddCommentCommand(
            user_id=user_id, card_id=CardID(card_id), body=self.body
        )

    def to_edit_dto(self, user_id: UserID, comment_id: uuid.UUID) -> EditCommentCommand:
        return EditCommentCommand(
            user_id=user_id, comment_id=CommentID(comment_id), body=self.body
        )


class WorklogRequest(Schema):
    day: date | None = None  # None: today, by UTC
    minutes: int = Field(ge=1, le=60_000)
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    clear_timer: bool = False  # the time comes from it

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> LogWorkCommand:
        return LogWorkCommand(
            user_id=user_id,
            card_id=CardID(card_id),
            day=self.day or clock.now().date(),
            minutes=self.minutes,
            note=self.note,
            clear_timer=self.clear_timer,
        )


class TimerRequest(Schema):
    is_running: bool


class MoveCardRequest(Schema):
    list_id: uuid.UUID
    position: int = Field(ge=0)

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> MoveCardCommand:
        return MoveCardCommand(
            user_id=user_id,
            card_id=CardID(card_id),
            list_id=ListID(self.list_id),
            position=self.position,
        )


class BoardResponse(Schema):
    id: uuid.UUID
    title: str
    key: str
    description: str | None
    background: str | None
    owner_id: uuid.UUID
    workspace_id: uuid.UUID
    is_shared: bool
    is_public: bool
    public_hash: str | None
    hidden_card_fields: list[CardField]
    background_url: str | None

    @classmethod
    def from_dto(cls, dto: BoardResultDTO) -> BoardResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            key=dto.key,
            description=dto.description,
            background=dto.background,
            owner_id=dto.owner_id.value,
            workspace_id=dto.workspace_id.value,
            is_shared=dto.is_shared,
            is_public=dto.is_public,
            public_hash=dto.public_hash,
            hidden_card_fields=sorted(dto.hidden_card_fields),
            background_url=background_url(dto.background_image),
        )


Right = Literal["view", "edit", "manage"]


def _right(right: BoardRight) -> Right:
    return cast("Right", right.name.lower())


class ListedBoardResponse(BoardResponse):
    right: Right

    @classmethod
    def from_listed(cls, dto: ListedBoardResultDTO) -> ListedBoardResponse:
        board = BoardResponse.from_dto(dto.board)
        return cls(**board.model_dump(), right=_right(dto.right))


class BoardPersonResponse(UserSummaryResponse):
    right: Right
    role: BoardRole | None  # null: here through the workspace

    @classmethod
    def from_person(cls, dto: BoardPersonResultDTO) -> BoardPersonResponse:
        person = UserSummaryResponse.from_dto(dto.person)
        return cls(**person.model_dump(), right=_right(dto.right), role=dto.role)


class LabelResponse(Schema):
    id: uuid.UUID
    name: str
    color: str

    @classmethod
    def from_dto(cls, dto: LabelResultDTO) -> LabelResponse:
        return cls(id=dto.id.value, name=dto.name, color=dto.color)


class PublicCardResponse(Schema):
    id: uuid.UUID
    number: int
    title: str
    description: str
    type: CardType
    priority: CardPriority
    label_ids: list[uuid.UUID]
    due_date: NaiveDatetime | None
    is_completed: bool

    @classmethod
    def from_dto(cls, dto: CardResultDTO) -> PublicCardResponse:
        return cls(
            id=dto.id.value,
            number=dto.number,
            title=dto.title,
            description=dto.description,
            type=dto.type,
            priority=dto.priority,
            label_ids=[id.value for id in dto.label_ids],
            due_date=dto.due_date,
            is_completed=dto.is_completed,
        )


class CardCountsResponse(Schema):
    comments: int
    attachments: int
    checklist_total: int
    checklist_done: int
    subtasks_total: int
    subtasks_done: int
    blocked_by: int


class CardResponse(PublicCardResponse):
    list_id: uuid.UUID
    assigned_to_id: uuid.UUID | None
    start_date: date | None
    version: int
    is_archived: bool
    estimate: int | None
    parent_id: uuid.UUID | None
    sprint_id: uuid.UUID | None
    in_backlog: bool
    counts: CardCountsResponse | None  # null: not loaded

    @classmethod
    def from_dto(cls, dto: CardResultDTO) -> CardResponse:
        return cls(
            **PublicCardResponse.from_dto(dto).model_dump(),
            list_id=dto.list_id.value,
            assigned_to_id=dto.assigned_to_id.value if dto.assigned_to_id else None,
            start_date=dto.start_date,
            version=dto.version,
            is_archived=dto.is_archived,
            estimate=dto.estimate,
            parent_id=dto.parent_id.value if dto.parent_id else None,
            sprint_id=dto.sprint_id.value if dto.sprint_id else None,
            in_backlog=dto.in_backlog,
            counts=(
                CardCountsResponse(
                    comments=dto.counts.comments,
                    attachments=dto.counts.attachments,
                    checklist_total=dto.counts.checklist_total,
                    checklist_done=dto.counts.checklist_done,
                    subtasks_total=dto.counts.subtasks_total,
                    subtasks_done=dto.counts.subtasks_done,
                    blocked_by=dto.counts.blocked_by,
                )
                if dto.counts
                else None
            ),
        )


class ListResponse(Schema):
    id: uuid.UUID
    title: str
    category: ListCategory
    card_limit: int | None
    cards: list[CardResponse]

    @classmethod
    def from_dto(cls, dto: ListResultDTO) -> ListResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            category=dto.category,
            card_limit=dto.card_limit,
            cards=[CardResponse.from_dto(card) for card in dto.cards],
        )


class PublicListResponse(Schema):
    id: uuid.UUID
    title: str
    cards: list[PublicCardResponse]

    @classmethod
    def from_dto(cls, dto: ListResultDTO) -> PublicListResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            cards=[PublicCardResponse.from_dto(card) for card in dto.cards],
        )


class CardBriefResponse(Schema):
    id: uuid.UUID
    number: int
    title: str
    type: CardType
    is_completed: bool

    @classmethod
    def from_dto(cls, dto: CardBriefResultDTO) -> CardBriefResponse:
        return cls(
            id=dto.id.value,
            number=dto.number,
            title=dto.title,
            type=dto.type,
            is_completed=dto.is_completed,
        )


class CardLinkResponse(Schema):
    id: uuid.UUID
    kind: LinkKind
    is_source: bool
    card: CardBriefResponse

    @classmethod
    def from_dto(cls, dto: CardLinkResultDTO) -> CardLinkResponse:
        return cls(
            id=dto.id.value,
            kind=dto.kind,
            is_source=dto.is_source,
            card=CardBriefResponse.from_dto(dto.card),
        )


class LinkCardsRequest(Schema):
    kind: LinkKind
    target_id: uuid.UUID

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> LinkCardsCommand:
        return LinkCardsCommand(
            user_id=user_id,
            kind=self.kind,
            source_id=CardID(card_id),
            target_id=CardID(self.target_id),
        )


class PlanCardRequest(Schema):
    """Without a sprint and not in the backlog the card is simply on the board."""

    sprint_id: uuid.UUID | None
    in_backlog: bool = False
    position: Annotated[int, Field(ge=0)] | None = None

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> PlanCardCommand:
        return PlanCardCommand(
            user_id=user_id,
            card_id=CardID(card_id),
            sprint_id=SprintID(self.sprint_id) if self.sprint_id else None,
            in_backlog=self.in_backlog,
            position=self.position,
        )


class CreateSprintRequest(Schema):
    name: Title


class EditSprintRequest(Schema):
    name: Title
    goal: str = Field(max_length=1000)
    start_date: date | None
    end_date: date | None

    @model_validator(mode="after")
    def _ends_after_start(self) -> Self:
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("The sprint ends before it starts")
        return self

    def to_dto(self, user_id: UserID, sprint_id: uuid.UUID) -> EditSprintCommand:
        return EditSprintCommand(
            user_id=user_id,
            sprint_id=SprintID(sprint_id),
            name=self.name,
            goal=self.goal,
            start_date=self.start_date,
            end_date=self.end_date,
        )


class CompleteSprintRequest(Schema):
    move_open_to: uuid.UUID | None  # null: the backlog


class SprintResponse(Schema):
    id: uuid.UUID
    name: str
    goal: str
    start_date: date | None
    end_date: date | None
    status: SprintStatus

    @classmethod
    def from_dto(cls, dto: SprintResultDTO) -> SprintResponse:
        return cls(
            id=dto.id.value,
            name=dto.name,
            goal=dto.goal,
            start_date=dto.start_date,
            end_date=dto.end_date,
            status=dto.status,
        )


class CardFilterBody(Schema):
    text: str = Field(default="", max_length=255)
    assignee_ids: list[uuid.UUID] = Field(default=[], max_length=100)
    label_ids: list[uuid.UUID] = Field(default=[], max_length=100)
    types: list[CardType] = Field(default=[], max_length=10)
    priorities: list[CardPriority] = Field(default=[], max_length=10)
    parent_ids: list[uuid.UUID] = Field(default=[], max_length=100)
    due: DueFilter | None = None


class SaveViewRequest(Schema):
    name: Title
    filter: CardFilterBody

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> SaveViewCommand:
        wanted = self.filter
        return SaveViewCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            name=self.name,
            filter=CardFilter(
                text=wanted.text,
                assignee_ids=tuple(UserID(id) for id in wanted.assignee_ids),
                label_ids=tuple(LabelID(id) for id in wanted.label_ids),
                types=tuple(wanted.types),
                priorities=tuple(wanted.priorities),
                parent_ids=tuple(CardID(id) for id in wanted.parent_ids),
                due=wanted.due,
            ),
        )


class ViewResponse(Schema):
    id: uuid.UUID
    name: str
    filter: CardFilterBody

    @classmethod
    def from_dto(cls, dto: ViewResultDTO) -> ViewResponse:
        wanted = dto.filter
        return cls(
            id=dto.id.value,
            name=dto.name,
            filter=CardFilterBody(
                text=wanted.text,
                assignee_ids=[id.value for id in wanted.assignee_ids],
                label_ids=[id.value for id in wanted.label_ids],
                types=list(wanted.types),
                priorities=list(wanted.priorities),
                parent_ids=[id.value for id in wanted.parent_ids],
                due=wanted.due,
            ),
        )


class FoundCardResponse(CardResponse):
    board_id: uuid.UUID
    board_title: str
    board_key: str
    list_title: str

    @classmethod
    def from_found(cls, dto: FoundCardResultDTO) -> FoundCardResponse:
        return cls(
            **CardResponse.from_dto(dto.card).model_dump(),
            board_id=dto.board_id.value,
            board_title=dto.board_title,
            board_key=dto.board_key,
            list_title=dto.list_title,
        )


class BoardDetailResponse(BoardResponse):
    lists: list[ListResponse]
    labels: list[LabelResponse]
    right: Right
    people: list[BoardPersonResponse]
    views: list[ViewResponse]
    sprints: list[SprintResponse]
    epics: list[CardBriefResponse]

    @classmethod
    def from_detail(cls, dto: BoardDetailResultDTO) -> BoardDetailResponse:
        return cls(
            **BoardResponse.from_dto(dto.board).model_dump(),
            lists=[ListResponse.from_dto(item) for item in dto.lists],
            labels=[LabelResponse.from_dto(label) for label in dto.labels],
            right=_right(dto.right),
            people=[BoardPersonResponse.from_person(person) for person in dto.people],
            views=[ViewResponse.from_dto(view) for view in dto.views],
            sprints=[SprintResponse.from_dto(sprint) for sprint in dto.sprints],
            epics=[CardBriefResponse.from_dto(card) for card in dto.epics],
        )


class PublicBoardResponse(Schema):
    title: str
    key: str
    description: str | None
    background: str | None
    hidden_card_fields: list[CardField]
    background_url: str | None
    lists: list[PublicListResponse]
    labels: list[LabelResponse]

    @classmethod
    def from_dto(cls, dto: PublicBoardResultDTO) -> PublicBoardResponse:
        return cls(
            title=dto.board.title,
            key=dto.board.key,
            description=dto.board.description,
            background=dto.board.background,
            hidden_card_fields=sorted(dto.board.hidden_card_fields),
            background_url=background_url(dto.board.background_image),
            lists=[PublicListResponse.from_dto(item) for item in dto.lists],
            labels=[LabelResponse.from_dto(label) for label in dto.labels],
        )


class ChecklistItemResponse(Schema):
    id: uuid.UUID
    title: str
    is_done: bool

    @classmethod
    def from_dto(cls, dto: ChecklistItemResultDTO) -> ChecklistItemResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            is_done=dto.is_done,
        )


class CommentResponse(Schema):
    id: uuid.UUID
    author_id: uuid.UUID
    body: str
    created_at: datetime
    edited_at: datetime | None

    @classmethod
    def from_dto(cls, dto: CommentResultDTO) -> CommentResponse:
        return cls(
            id=dto.id.value,
            author_id=dto.author_id.value,
            body=dto.body,
            created_at=dto.created_at,
            edited_at=dto.edited_at,
        )


class WorklogResponse(Schema):
    id: uuid.UUID
    author_id: uuid.UUID
    day: date
    minutes: int
    note: str
    created_at: datetime

    @classmethod
    def from_dto(cls, dto: WorklogResultDTO) -> WorklogResponse:
        return cls(
            id=dto.id.value,
            author_id=dto.author_id.value,
            day=dto.day,
            minutes=dto.minutes,
            note=dto.note,
            created_at=dto.created_at,
        )


class TimerResponse(Schema):
    card_id: uuid.UUID
    card_number: int
    card_title: str
    board_id: uuid.UUID
    board_key: str
    seconds: int
    is_running: bool
    is_completed: bool

    @classmethod
    def from_dto(cls, dto: TimerResultDTO) -> TimerResponse:
        return cls(
            card_id=dto.card_id.value,
            card_number=dto.card_number,
            card_title=dto.card_title,
            board_id=dto.board_id.value,
            board_key=dto.board_key,
            seconds=dto.seconds,
            is_running=dto.is_running,
            is_completed=dto.is_completed,
        )


class DayTimeResponse(Schema):
    user_id: uuid.UUID
    day: date
    minutes: int


class CardTimeResponse(Schema):
    board_id: uuid.UUID
    board_key: str
    card_number: int
    card_title: str
    minutes: int


class TimeReportResponse(Schema):
    shows_others: bool
    people: list[UserSummaryResponse]
    days: list[DayTimeResponse]
    cards: list[CardTimeResponse]

    @classmethod
    def from_dto(cls, dto: TimeReportResultDTO) -> TimeReportResponse:
        return cls(
            shows_others=dto.shows_others,
            people=[UserSummaryResponse.from_dto(user) for user in dto.people],
            days=[
                DayTimeResponse(
                    user_id=item.author_id.value, day=item.day, minutes=item.minutes
                )
                for item in dto.days
            ],
            cards=[
                CardTimeResponse(
                    board_id=item.board_id.value,
                    board_key=item.board_key,
                    card_number=item.card_number,
                    card_title=item.card_title,
                    minutes=item.minutes,
                )
                for item in dto.cards
            ],
        )


class AttachmentResponse(Schema):
    id: uuid.UUID
    uploaded_by_id: uuid.UUID
    filename: str
    content_type: str
    size: int
    created_at: datetime

    @classmethod
    def from_dto(cls, dto: AttachmentResultDTO) -> AttachmentResponse:
        return cls(
            id=dto.id.value,
            uploaded_by_id=dto.uploaded_by_id.value,
            filename=dto.filename,
            content_type=dto.content_type,
            size=dto.size,
            created_at=dto.created_at,
        )


class ActivityResponse(Schema):
    id: uuid.UUID
    actor_id: uuid.UUID
    kind: ActivityKind
    data: dict[str, Any]
    created_at: datetime

    @classmethod
    def from_dto(cls, dto: ActivityResultDTO) -> ActivityResponse:
        return cls(
            id=dto.id.value,
            actor_id=dto.actor_id.value,
            kind=dto.kind,
            data=dto.data,
            created_at=dto.created_at,
        )


class AttachmentUrlResponse(Schema):
    url: str


class CardDetailResponse(CardResponse):
    checklist: list[ChecklistItemResponse]
    comments: list[CommentResponse]
    worklogs: list[WorklogResponse]
    attachments: list[AttachmentResponse]
    activity: list[ActivityResponse]
    is_watching: bool
    parent: CardBriefResponse | None
    children: list[CardBriefResponse]
    links: list[CardLinkResponse]
    development: list[DevLinkResponse]
    people: list[UserSummaryResponse]

    @classmethod
    def from_detail(cls, dto: CardDetailResultDTO) -> CardDetailResponse:
        return cls(
            **CardResponse.from_dto(dto.card).model_dump(),
            checklist=[ChecklistItemResponse.from_dto(i) for i in dto.checklist],
            comments=[CommentResponse.from_dto(item) for item in dto.comments],
            worklogs=[WorklogResponse.from_dto(item) for item in dto.worklogs],
            attachments=[AttachmentResponse.from_dto(i) for i in dto.attachments],
            activity=[ActivityResponse.from_dto(item) for item in dto.activity],
            is_watching=dto.is_watching,
            parent=CardBriefResponse.from_dto(dto.parent) if dto.parent else None,
            children=[CardBriefResponse.from_dto(card) for card in dto.children],
            links=[CardLinkResponse.from_dto(link) for link in dto.links],
            development=[DevLinkResponse.from_dto(link) for link in dto.development],
            people=[UserSummaryResponse.from_dto(user) for user in dto.people],
        )


class TotalsResponse(Schema):
    cards: int
    points: int
    done_cards: int
    done_points: int

    @classmethod
    def from_totals(cls, totals: Totals) -> TotalsResponse:
        return cls(
            cards=totals.cards,
            points=totals.points,
            done_cards=totals.done_cards,
            done_points=totals.done_points,
        )


class BurndownPointResponse(TotalsResponse):
    moment: datetime


class BurndownResponse(Schema):
    ends_at: datetime | None
    points: list[BurndownPointResponse]

    @classmethod
    def from_dto(cls, dto: BurndownResultDTO) -> BurndownResponse:
        return cls(
            ends_at=dto.ends_at,
            points=[
                BurndownPointResponse(
                    **TotalsResponse.from_totals(point.totals).model_dump(),
                    moment=point.moment,
                )
                for point in dto.points
            ],
        )


class SprintVelocityResponse(Schema):
    sprint: SprintResponse
    at_start: TotalsResponse
    at_end: TotalsResponse

    @classmethod
    def from_dto(cls, dto: SprintVelocityResultDTO) -> SprintVelocityResponse:
        return cls(
            sprint=SprintResponse.from_dto(dto.sprint),
            at_start=TotalsResponse.from_totals(dto.at_start),
            at_end=TotalsResponse.from_totals(dto.at_end),
        )


class CardCycleResponse(Schema):
    card: CardBriefResponse
    started_at: datetime
    completed_at: datetime

    @classmethod
    def from_dto(cls, dto: CardCycleResultDTO) -> CardCycleResponse:
        return cls(
            card=CardBriefResponse.from_dto(dto.card),
            started_at=dto.started_at,
            completed_at=dto.completed_at,
        )


class DevLinkResponse(Schema):
    kind: DevLinkKind
    url: str
    title: str
    state: PullRequestState | None

    @classmethod
    def from_dto(cls, dto: DevLinkResultDTO) -> DevLinkResponse:
        return cls(kind=dto.kind, url=dto.url, title=dto.title, state=dto.state)


class AutomationRequest(Schema):
    trigger: Trigger
    trigger_list_id: uuid.UUID | None = None
    action: AutomatedAction
    value: str | None = Field(default=None, max_length=36)

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> AddAutomationCommand:
        return AddAutomationCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            trigger=self.trigger,
            trigger_list_id=(
                ListID(self.trigger_list_id) if self.trigger_list_id else None
            ),
            action=self.action,
            value=self.value,
        )


class AutomationResponse(Schema):
    id: uuid.UUID
    trigger: Trigger
    trigger_list_id: uuid.UUID | None
    action: AutomatedAction
    value: str | None

    @classmethod
    def from_dto(cls, dto: AutomationResultDTO) -> AutomationResponse:
        return cls(
            id=dto.id.value,
            trigger=dto.trigger,
            trigger_list_id=dto.trigger_list_id.value if dto.trigger_list_id else None,
            action=dto.action,
            value=dto.value,
        )


class WebhookRequest(Schema):
    url: Annotated[HttpUrl, Field(max_length=2000)]

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> AddWebhookCommand:
        return AddWebhookCommand(
            user_id=user_id, board_id=BoardID(board_id), url=str(self.url)
        )


class WebhookResponse(Schema):
    id: uuid.UUID
    url: str
    last_sent_at: datetime | None
    last_error: str | None
    secret: str | None  # only in the answer that makes it

    @classmethod
    def from_dto(cls, dto: WebhookResultDTO) -> WebhookResponse:
        return cls(
            id=dto.id.value,
            url=dto.url,
            last_sent_at=dto.last_sent_at,
            last_error=dto.last_error,
            secret=dto.secret,
        )


class GitHubConnectionResponse(Schema):
    id: uuid.UUID
    secret: str | None  # only in the answer that makes it

    @classmethod
    def from_dto(cls, dto: GitHubConnectionResultDTO) -> GitHubConnectionResponse:
        return cls(id=dto.id.value, secret=dto.secret)


class IntegrationsResponse(Schema):
    automations: list[AutomationResponse]
    webhooks: list[WebhookResponse]
    github: GitHubConnectionResponse | None

    @classmethod
    def from_dto(cls, dto: IntegrationsResultDTO) -> IntegrationsResponse:
        return cls(
            automations=[AutomationResponse.from_dto(i) for i in dto.automations],
            webhooks=[WebhookResponse.from_dto(item) for item in dto.webhooks],
            github=(
                GitHubConnectionResponse.from_dto(dto.github) if dto.github else None
            ),
        )
