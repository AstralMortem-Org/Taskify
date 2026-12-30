import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, cast

from pydantic import Field, NaiveDatetime, StringConstraints

from boards.application.commands import (
    AddChecklistItemCommand,
    AddCommentCommand,
    AddMemberCommand,
    CreateBoardCommand,
    CreateCardCommand,
    CreateLabelCommand,
    CreateListCommand,
    EditBoardCommand,
    EditCardCommand,
    EditChecklistItemCommand,
    EditCommentCommand,
    EditLabelCommand,
    MoveBoardCommand,
    MoveCardCommand,
    MoveListCommand,
    RenameListCommand,
    SaveViewCommand,
    SetBoardVisibilityCommand,
)
from boards.application.queries import (
    ActivityResultDTO,
    AttachmentResultDTO,
    BoardDetailResultDTO,
    BoardPersonResultDTO,
    BoardResultDTO,
    CardDetailResultDTO,
    CardResultDTO,
    ChecklistItemResultDTO,
    CommentResultDTO,
    FoundCardResultDTO,
    LabelResultDTO,
    ListedBoardResultDTO,
    ListResultDTO,
    PublicBoardResultDTO,
    ViewResultDTO,
)
from boards.domain.entities import CardFields, CardFilter
from boards.domain.enums import (
    ActivityKind,
    BoardRight,
    BoardRole,
    CardPriority,
    CardType,
    DueFilter,
)
from boards.domain.ids import (
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    ListID,
)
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


class ListRequest(Schema):
    title: Title

    def to_create_dto(self, user_id: UserID, board_id: uuid.UUID) -> CreateListCommand:
        return CreateListCommand(
            user_id=user_id, board_id=BoardID(board_id), title=self.title
        )

    def to_rename_dto(self, user_id: UserID, list_id: uuid.UUID) -> RenameListCommand:
        return RenameListCommand(
            user_id=user_id, list_id=ListID(list_id), title=self.title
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

    def to_dto(self, user_id: UserID, list_id: uuid.UUID) -> CreateCardCommand:
        return CreateCardCommand(
            user_id=user_id,
            list_id=ListID(list_id),
            title=self.title,
            description=self.description,
        )


class EditCardRequest(Schema):
    """The whole editable state: a null assignee or due date clears it."""

    version: int
    title: Title
    description: str
    type: CardType
    priority: CardPriority
    assigned_to_id: uuid.UUID | None
    due_date: NaiveDatetime | None
    is_completed: bool
    label_ids: list[uuid.UUID]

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
                due_date=self.due_date,
                is_completed=self.is_completed,
                label_ids=frozenset(LabelID(id) for id in self.label_ids),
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


class CardResponse(PublicCardResponse):
    list_id: uuid.UUID
    assigned_to_id: uuid.UUID | None
    version: int
    is_archived: bool
    counts: CardCountsResponse | None  # null: not loaded

    @classmethod
    def from_dto(cls, dto: CardResultDTO) -> CardResponse:
        return cls(
            **PublicCardResponse.from_dto(dto).model_dump(),
            list_id=dto.list_id.value,
            assigned_to_id=dto.assigned_to_id.value if dto.assigned_to_id else None,
            version=dto.version,
            is_archived=dto.is_archived,
            counts=(
                CardCountsResponse(
                    comments=dto.counts.comments,
                    attachments=dto.counts.attachments,
                    checklist_total=dto.counts.checklist_total,
                    checklist_done=dto.counts.checklist_done,
                )
                if dto.counts
                else None
            ),
        )


class ListResponse(Schema):
    id: uuid.UUID
    title: str
    cards: list[CardResponse]

    @classmethod
    def from_dto(cls, dto: ListResultDTO) -> ListResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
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


class CardFilterBody(Schema):
    text: str = Field(default="", max_length=255)
    assignee_ids: list[uuid.UUID] = Field(default=[], max_length=100)
    label_ids: list[uuid.UUID] = Field(default=[], max_length=100)
    types: list[CardType] = Field(default=[], max_length=10)
    priorities: list[CardPriority] = Field(default=[], max_length=10)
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

    @classmethod
    def from_detail(cls, dto: BoardDetailResultDTO) -> BoardDetailResponse:
        return cls(
            **BoardResponse.from_dto(dto.board).model_dump(),
            lists=[ListResponse.from_dto(item) for item in dto.lists],
            labels=[LabelResponse.from_dto(label) for label in dto.labels],
            right=_right(dto.right),
            people=[BoardPersonResponse.from_person(person) for person in dto.people],
            views=[ViewResponse.from_dto(view) for view in dto.views],
        )


class PublicBoardResponse(Schema):
    title: str
    key: str
    description: str | None
    background: str | None
    lists: list[PublicListResponse]
    labels: list[LabelResponse]

    @classmethod
    def from_dto(cls, dto: PublicBoardResultDTO) -> PublicBoardResponse:
        return cls(
            title=dto.board.title,
            key=dto.board.key,
            description=dto.board.description,
            background=dto.board.background,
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
    attachments: list[AttachmentResponse]
    activity: list[ActivityResponse]
    is_watching: bool
    people: list[UserSummaryResponse]

    @classmethod
    def from_detail(cls, dto: CardDetailResultDTO) -> CardDetailResponse:
        return cls(
            **CardResponse.from_dto(dto.card).model_dump(),
            checklist=[ChecklistItemResponse.from_dto(i) for i in dto.checklist],
            comments=[CommentResponse.from_dto(item) for item in dto.comments],
            attachments=[AttachmentResponse.from_dto(i) for i in dto.attachments],
            activity=[ActivityResponse.from_dto(item) for item in dto.activity],
            is_watching=dto.is_watching,
            people=[UserSummaryResponse.from_dto(user) for user in dto.people],
        )
