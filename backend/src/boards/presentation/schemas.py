import uuid
from typing import Annotated

from pydantic import Field, NaiveDatetime, StringConstraints

from boards.application.commands import (
    CreateBoardCommand,
    CreateCardCommand,
    CreateListCommand,
    EditBoardCommand,
    EditCardCommand,
    MoveCardCommand,
    MoveListCommand,
    RenameListCommand,
    SetBoardVisibilityCommand,
)
from boards.application.queries import (
    BoardDetailResultDTO,
    BoardResultDTO,
    BoardsResultDTO,
    CardResultDTO,
    ListResultDTO,
    PublicBoardResultDTO,
)
from boards.domain.ids import BoardID, CardID, ListID
from shared.presentation.http.schemas import Schema
from users.domain.ids import UserID
from users.presentation.schemas import UserSummaryResponse

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]


class BoardRequest(Schema):
    """The whole editable state: a null description or background clears it."""

    title: Title
    description: str | None = None
    background: HexColor | None = None

    def to_create_dto(self, user_id: UserID) -> CreateBoardCommand:
        return CreateBoardCommand(
            user_id=user_id,
            title=self.title,
            description=self.description,
            background=self.background,
        )

    def to_edit_dto(self, user_id: UserID, board_id: uuid.UUID) -> EditBoardCommand:
        return EditBoardCommand(
            user_id=user_id,
            board_id=BoardID(board_id),
            title=self.title,
            description=self.description,
            background=self.background,
        )


class BoardVisibilityRequest(Schema):
    is_public: bool

    def to_dto(self, user_id: UserID, board_id: uuid.UUID) -> SetBoardVisibilityCommand:
        return SetBoardVisibilityCommand(
            user_id=user_id, board_id=BoardID(board_id), is_public=self.is_public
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

    title: Title
    description: str
    assigned_to_id: uuid.UUID | None
    due_date: NaiveDatetime | None
    is_completed: bool

    def to_dto(self, user_id: UserID, card_id: uuid.UUID) -> EditCardCommand:
        return EditCardCommand(
            user_id=user_id,
            card_id=CardID(card_id),
            title=self.title,
            description=self.description,
            assigned_to_id=(
                UserID(self.assigned_to_id) if self.assigned_to_id else None
            ),
            due_date=self.due_date,
            is_completed=self.is_completed,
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
    description: str | None
    background: str | None
    owner_id: uuid.UUID
    is_public: bool
    public_hash: str | None

    @classmethod
    def from_dto(cls, dto: BoardResultDTO) -> BoardResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            description=dto.description,
            background=dto.background,
            owner_id=dto.owner_id.value,
            is_public=dto.is_public,
            public_hash=dto.public_hash,
        )


class BoardsResponse(Schema):
    owned: list[BoardResponse]
    joined: list[BoardResponse]

    @classmethod
    def from_dto(cls, dto: BoardsResultDTO) -> BoardsResponse:
        return cls(
            owned=[BoardResponse.from_dto(board) for board in dto.owned],
            joined=[BoardResponse.from_dto(board) for board in dto.joined],
        )


class PublicCardResponse(Schema):
    id: uuid.UUID
    title: str
    description: str
    due_date: NaiveDatetime | None
    is_completed: bool

    @classmethod
    def from_dto(cls, dto: CardResultDTO) -> PublicCardResponse:
        return cls(
            id=dto.id.value,
            title=dto.title,
            description=dto.description,
            due_date=dto.due_date,
            is_completed=dto.is_completed,
        )


class CardResponse(Schema):
    id: uuid.UUID
    list_id: uuid.UUID
    title: str
    description: str
    assigned_to_id: uuid.UUID | None
    due_date: NaiveDatetime | None
    is_completed: bool

    @classmethod
    def from_dto(cls, dto: CardResultDTO) -> CardResponse:
        return cls(
            id=dto.id.value,
            list_id=dto.list_id.value,
            title=dto.title,
            description=dto.description,
            assigned_to_id=dto.assigned_to_id.value if dto.assigned_to_id else None,
            due_date=dto.due_date,
            is_completed=dto.is_completed,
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


class BoardDetailResponse(BoardResponse):
    lists: list[ListResponse]
    owner: UserSummaryResponse
    members: list[UserSummaryResponse]

    @classmethod
    def from_detail(cls, dto: BoardDetailResultDTO) -> BoardDetailResponse:
        return cls(
            **BoardResponse.from_dto(dto.board).model_dump(),
            lists=[ListResponse.from_dto(item) for item in dto.lists],
            owner=UserSummaryResponse.from_dto(dto.owner),
            members=[UserSummaryResponse.from_dto(user) for user in dto.members],
        )


class PublicBoardResponse(Schema):
    title: str
    description: str | None
    background: str | None
    lists: list[PublicListResponse]

    @classmethod
    def from_dto(cls, dto: PublicBoardResultDTO) -> PublicBoardResponse:
        return cls(
            title=dto.board.title,
            description=dto.board.description,
            background=dto.board.background,
            lists=[PublicListResponse.from_dto(item) for item in dto.lists],
        )
