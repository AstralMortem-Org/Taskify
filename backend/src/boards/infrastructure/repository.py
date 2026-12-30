from collections.abc import Sequence

from sqlalchemy import Select, select, update

from boards.domain.entities import Board, BoardList, Card
from boards.domain.ids import BoardID, CardID, ListID
from boards.domain.repository import (
    IBoardRepository,
    ICardRepository,
    IListRepository,
)
from boards.infrastructure.orm import BoardMemberORM, BoardORM, CardORM, ListORM
from shared.infrastructure.db.repository import BaseSARepository
from users.domain.ids import UserID


class SABoardRepository(BaseSARepository[Board, BoardORM, BoardID], IBoardRepository):
    orm_model = BoardORM

    def map_to_entity(self, model: BoardORM) -> Board:
        return Board(
            id=BoardID(model.id),
            title=model.title,
            description=model.description,
            background=model.background or None,
            owner_id=UserID(model.owner_id),
            is_public=bool(model.is_public),
            public_hash=model.public_hash,
            member_ids={UserID(member.user_id) for member in model.members},
        )

    def map_to_model(self, entity: Board) -> BoardORM:
        model = BoardORM(id=entity.id.value, owner_id=entity.owner_id.value, members=[])
        self.update_model(model, entity)
        return model

    def update_model(self, model: BoardORM, entity: Board) -> None:
        model.title = entity.title
        model.description = entity.description
        model.background = entity.background
        model.is_public = entity.is_public
        model.public_hash = entity.public_hash

        wanted = {member_id.value for member_id in entity.member_ids}
        kept = [member for member in model.members if member.user_id in wanted]
        added = wanted - {member.user_id for member in kept}
        model.members = kept + [BoardMemberORM(user_id=user_id) for user_id in added]

    async def get_public(self, public_hash: str) -> Board | None:
        model = await self._session.scalar(
            select(BoardORM).where(
                BoardORM.public_hash == public_hash, BoardORM.is_public.is_(True)
            )
        )
        return self.map_to_entity(model) if model is not None else None

    async def list_owned(self, user_id: UserID) -> list[Board]:
        return await self._list(
            select(BoardORM).where(BoardORM.owner_id == user_id.value)
        )

    async def list_joined(self, user_id: UserID) -> list[Board]:
        return await self._list(
            select(BoardORM).where(
                BoardORM.members.any(BoardMemberORM.user_id == user_id.value)
            )
        )

    async def _list(self, stmt: Select[BoardORM]) -> list[Board]:
        rows = await self._session.scalars(
            stmt.order_by(BoardORM.updated_at.desc(), BoardORM.id)
        )
        return [self.map_to_entity(row) for row in rows]


class SAListRepository(BaseSARepository[BoardList, ListORM, ListID], IListRepository):
    orm_model = ListORM

    def map_to_entity(self, model: ListORM) -> BoardList:
        return BoardList(
            id=ListID(model.id),
            board_id=BoardID(model.board_id),
            title=model.title,
            position=model.position,
        )

    def map_to_model(self, entity: BoardList) -> ListORM:
        model = ListORM(id=entity.id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: ListORM, entity: BoardList) -> None:
        model.board_id = entity.board_id.value
        model.title = entity.title
        model.position = entity.position

    async def list_by_board(self, board_id: BoardID) -> list[BoardList]:
        rows = await self._session.scalars(
            select(ListORM)
            .where(ListORM.board_id == board_id.value)
            .order_by(ListORM.position, ListORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def save_positions(self, lists: Sequence[BoardList]) -> None:
        await self._session.execute(
            update(ListORM),
            [{"id": item.id.value, "position": item.position} for item in lists],
        )


class SACardRepository(BaseSARepository[Card, CardORM, CardID], ICardRepository):
    orm_model = CardORM

    def map_to_entity(self, model: CardORM) -> Card:
        return Card(
            id=CardID(model.id),
            list_id=ListID(model.list_id),
            title=model.title,
            description=model.description,
            position=model.position,
            assigned_to_id=(
                UserID(model.assigned_to_id) if model.assigned_to_id else None
            ),
            due_date=model.due_date,
            is_completed=model.is_completed,
        )

    def map_to_model(self, entity: Card) -> CardORM:
        model = CardORM(id=entity.id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: CardORM, entity: Card) -> None:
        model.list_id = entity.list_id.value
        model.title = entity.title
        model.description = entity.description
        model.position = entity.position
        model.assigned_to_id = (
            entity.assigned_to_id.value if entity.assigned_to_id else None
        )
        model.due_date = entity.due_date
        model.is_completed = entity.is_completed

    async def list_by_board(self, board_id: BoardID) -> list[Card]:
        return await self._list(
            select(CardORM)
            .join(ListORM, CardORM.list_id == ListORM.id)
            .where(ListORM.board_id == board_id.value)
        )

    async def list_by_list(self, list_id: ListID) -> list[Card]:
        return await self._list(select(CardORM).where(CardORM.list_id == list_id.value))

    async def _list(self, stmt: Select[CardORM]) -> list[Card]:
        rows = await self._session.scalars(
            stmt.order_by(CardORM.position, CardORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def save_positions(self, cards: Sequence[Card]) -> None:
        await self._session.execute(
            update(CardORM),
            [
                {
                    "id": card.id.value,
                    "list_id": card.list_id.value,
                    "position": card.position,
                }
                for card in cards
            ],
        )
