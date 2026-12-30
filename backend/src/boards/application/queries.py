from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from boards.domain.entities import Board, BoardList, Card
from boards.domain.ids import BoardID, CardID, ListID
from shared.application.queries import Query, QueryResultDTO
from users.application.queries import UserSummaryResultDTO
from users.domain.ids import UserID


@dataclass(slots=True, frozen=True)
class ListBoardsQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class GetBoardQuery(Query):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class GetPublicBoardQuery(Query):
    public_hash: str


@dataclass(slots=True, frozen=True)
class BoardResultDTO(QueryResultDTO):
    id: BoardID
    title: str
    description: str | None
    background: str | None
    owner_id: UserID
    is_public: bool
    public_hash: str | None

    @classmethod
    def from_entity(cls, board: Board) -> BoardResultDTO:
        return cls(
            id=board.id,
            title=board.title,
            description=board.description,
            background=board.background,
            owner_id=board.owner_id,
            is_public=board.is_public,
            public_hash=board.public_hash if board.is_public else None,
        )


@dataclass(slots=True, frozen=True)
class CardResultDTO(QueryResultDTO):
    id: CardID
    list_id: ListID
    title: str
    description: str
    position: int
    assigned_to_id: UserID | None
    due_date: datetime | None
    is_completed: bool

    @classmethod
    def from_entity(cls, card: Card) -> CardResultDTO:
        return cls(
            id=card.id,
            list_id=card.list_id,
            title=card.title,
            description=card.description,
            position=card.position,
            assigned_to_id=card.assigned_to_id,
            due_date=card.due_date,
            is_completed=card.is_completed,
        )


@dataclass(slots=True, frozen=True)
class ListResultDTO(QueryResultDTO):
    id: ListID
    board_id: BoardID
    title: str
    position: int
    cards: list[CardResultDTO]

    @classmethod
    def from_entity(
        cls, board_list: BoardList, cards: Sequence[Card] = ()
    ) -> ListResultDTO:
        return cls(
            id=board_list.id,
            board_id=board_list.board_id,
            title=board_list.title,
            position=board_list.position,
            cards=[
                CardResultDTO.from_entity(card)
                for card in cards
                if card.list_id == board_list.id
            ],
        )


@dataclass(slots=True, frozen=True)
class BoardsResultDTO(QueryResultDTO):
    owned: list[BoardResultDTO]
    joined: list[BoardResultDTO]


@dataclass(slots=True, frozen=True)
class BoardDetailResultDTO(QueryResultDTO):
    board: BoardResultDTO
    lists: list[ListResultDTO]
    owner: UserSummaryResultDTO
    members: list[UserSummaryResultDTO]


@dataclass(slots=True, frozen=True)
class PublicBoardResultDTO(QueryResultDTO):
    """No owner, members or assignees: anybody with the link can read it."""

    board: BoardResultDTO
    lists: list[ListResultDTO]
