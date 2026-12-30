import uuid
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, Select, and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from boards.domain.entities import (
    Activity,
    Attachment,
    Board,
    BoardList,
    Card,
    CardFilter,
    ChecklistItem,
    Comment,
    Label,
    SavedView,
)
from boards.domain.enums import (
    ActivityKind,
    BoardRole,
    CardPriority,
    CardType,
    DueFilter,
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
from boards.domain.repository import (
    CardCounts,
    FoundCard,
    IActivityRepository,
    IAttachmentRepository,
    IBoardRepository,
    ICardRepository,
    IChecklistRepository,
    ICommentRepository,
    ILabelRepository,
    IListRepository,
    IViewRepository,
    IWatcherRepository,
)
from boards.infrastructure.orm import (
    ActivityORM,
    AttachmentORM,
    BoardMemberORM,
    BoardORM,
    CardLabelORM,
    CardORM,
    CardWatcherORM,
    ChecklistItemORM,
    CommentORM,
    LabelORM,
    ListORM,
    SavedViewORM,
)
from shared.infrastructure.db.repository import BaseSARepository
from users.domain.ids import UserID
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


def _accessible(
    user_id: UserID, roles: Mapping[WorkspaceID, WorkspaceRole]
) -> ColumnElement[bool]:
    # The same rules as Board.right_of(), or a board would be hidden or refused.
    managed = [id.value for id, role in roles.items() if role is WorkspaceRole.ADMIN]
    return or_(
        BoardORM.workspace_id.in_(managed),
        and_(
            BoardORM.workspace_id.in_([id.value for id in roles]),
            or_(BoardORM.is_shared, BoardORM.owner_id == user_id.value),
        ),
        BoardORM.members.any(BoardMemberORM.user_id == user_id.value),
    )


class SABoardRepository(BaseSARepository[Board, BoardORM, BoardID], IBoardRepository):
    orm_model = BoardORM

    def map_to_entity(self, model: BoardORM) -> Board:
        return Board(
            id=BoardID(model.id),
            workspace_id=WorkspaceID(model.workspace_id),
            is_shared=model.is_shared,
            title=model.title,
            key=model.key,
            description=model.description,
            background=model.background or None,
            owner_id=UserID(model.owner_id),
            is_public=bool(model.is_public),
            public_hash=model.public_hash,
            members={
                UserID(member.user_id): BoardRole(member.role)
                for member in model.members
            },
        )

    def map_to_model(self, entity: Board) -> BoardORM:
        model = BoardORM(id=entity.id.value, members=[])
        self.update_model(model, entity)
        return model

    def update_model(self, model: BoardORM, entity: Board) -> None:
        model.workspace_id = entity.workspace_id.value
        model.owner_id = entity.owner_id.value
        model.is_shared = entity.is_shared
        model.title = entity.title
        model.key = entity.key
        model.description = entity.description
        model.background = entity.background
        model.is_public = entity.is_public
        model.public_hash = entity.public_hash

        existing = {member.user_id: member for member in model.members}
        members = []
        for user_id, role in entity.members.items():
            member = existing.get(user_id.value) or BoardMemberORM(
                user_id=user_id.value
            )
            member.role = role
            members.append(member)
        model.members = members

    async def take_card_number(self, board_id: BoardID) -> int:
        following = await self._session.scalar(
            update(BoardORM)
            .where(BoardORM.id == board_id.value)
            # Not an edit of the board: it must not climb the list of boards.
            .values(
                next_card_number=BoardORM.next_card_number + 1,
                updated_at=BoardORM.updated_at,
            )
            .returning(BoardORM.next_card_number)
            .execution_options(synchronize_session=False)
        )
        assert following is not None  # callers have just loaded the board
        return following - 1

    async def get_public(self, public_hash: str) -> Board | None:
        model = await self._session.scalar(
            select(BoardORM).where(
                BoardORM.public_hash == public_hash, BoardORM.is_public.is_(True)
            )
        )
        return self.map_to_entity(model) if model is not None else None

    async def list_accessible(
        self, user_id: UserID, roles: Mapping[WorkspaceID, WorkspaceRole]
    ) -> list[Board]:
        rows = await self._session.scalars(
            select(BoardORM)
            .where(_accessible(user_id, roles))
            .order_by(BoardORM.updated_at.desc(), BoardORM.id)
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
            board_id=BoardID(model.board_id),
            list_id=ListID(model.list_id),
            number=model.number,
            title=model.title,
            description=model.description,
            position=model.position,
            type=CardType(model.type),
            priority=CardPriority(model.priority),
            assigned_to_id=(
                UserID(model.assigned_to_id) if model.assigned_to_id else None
            ),
            due_date=model.due_date,
            is_completed=model.is_completed,
            archived_at=model.archived_at,
            label_ids=frozenset(LabelID(row.label_id) for row in model.labels),
            version=model.version,
        )

    def map_to_model(self, entity: Card) -> CardORM:
        model = CardORM(
            id=entity.id.value,
            board_id=entity.board_id.value,
            number=entity.number,
            labels=[],
        )
        self.update_model(model, entity)
        return model

    def update_model(self, model: CardORM, entity: Card) -> None:
        model.list_id = entity.list_id.value
        model.title = entity.title
        model.description = entity.description
        model.position = entity.position
        model.type = entity.type
        model.priority = entity.priority
        model.version = entity.version
        model.assigned_to_id = (
            entity.assigned_to_id.value if entity.assigned_to_id else None
        )
        model.due_date = entity.due_date
        model.is_completed = entity.is_completed
        model.archived_at = entity.archived_at

        wanted = {label_id.value for label_id in entity.label_ids}
        kept = [row for row in model.labels if row.label_id in wanted]
        added = wanted - {row.label_id for row in kept}
        model.labels = kept + [CardLabelORM(label_id=label_id) for label_id in added]

    async def get_locked(self, id: CardID) -> Card | None:
        model = await self._session.scalar(
            select(CardORM).where(CardORM.id == id.value).with_for_update()
        )
        return self.map_to_entity(model) if model is not None else None

    async def count_details(self, board_id: BoardID) -> dict[CardID, CardCounts]:
        counts: dict[uuid.UUID, dict[str, int]] = {}
        queries = (
            select(CommentORM.card_id, func.count().label("comments")),
            select(AttachmentORM.card_id, func.count().label("attachments")),
            select(
                ChecklistItemORM.card_id,
                func.count().label("checklist_total"),
                func.count().filter(ChecklistItemORM.is_done).label("checklist_done"),
            ),
        )
        for query in queries:
            card_id = query.selected_columns.card_id
            rows = await self._session.execute(
                query.join(CardORM, CardORM.id == card_id)
                .where(CardORM.board_id == board_id.value)
                .group_by(card_id)
            )
            for row in rows.mappings():
                values = dict(row)
                counts.setdefault(values.pop("card_id"), {}).update(values)
        return {CardID(id): CardCounts(**values) for id, values in counts.items()}

    async def claim_due(
        self, *, after: datetime, until: datetime, limit: int
    ) -> list[Card]:
        due = (
            select(CardORM.id)
            .where(
                CardORM.due_date > after,
                CardORM.due_date <= until,
                CardORM.is_completed.is_(False),
                CardORM.archived_at.is_(None),
                CardORM.reminded_for.is_distinct_from(CardORM.due_date),
            )
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        rows = await self._session.scalars(
            update(CardORM)
            .where(CardORM.id.in_(due.scalar_subquery()))
            .values(reminded_for=CardORM.due_date, updated_at=CardORM.updated_at)
            .returning(CardORM)
        )
        return [self.map_to_entity(row) for row in rows]

    async def list_by_board(self, board_id: BoardID) -> list[Card]:
        return await self._list(CardORM.board_id == board_id.value)

    async def list_by_list(self, list_id: ListID) -> list[Card]:
        return await self._list(CardORM.list_id == list_id.value)

    async def _list(self, condition: ColumnElement[bool]) -> list[Card]:
        rows = await self._session.scalars(
            select(CardORM)
            .where(condition, CardORM.archived_at.is_(None))
            .order_by(CardORM.position, CardORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def list_archived(
        self, *, board_id: BoardID | None = None, list_id: ListID | None = None
    ) -> list[Card]:
        stmt = select(CardORM).where(CardORM.archived_at.is_not(None))
        if board_id is not None:
            stmt = stmt.where(CardORM.board_id == board_id.value)
        if list_id is not None:
            stmt = stmt.where(CardORM.list_id == list_id.value)
        rows = await self._session.scalars(stmt.order_by(CardORM.archived_at.desc()))
        return [self.map_to_entity(row) for row in rows]

    async def search(
        self,
        user_id: UserID,
        roles: Mapping[WorkspaceID, WorkspaceRole],
        *,
        text: str,
        open_and_assigned_to: UserID | None,
        limit: int,
    ) -> list[FoundCard]:
        stmt = (
            select(CardORM, BoardORM.title, BoardORM.key, ListORM.title)
            .join(BoardORM, BoardORM.id == CardORM.board_id)
            .join(ListORM, ListORM.id == CardORM.list_id)
            .where(_accessible(user_id, roles))
            .limit(limit)
        )
        if open_and_assigned_to is not None:
            stmt = stmt.where(
                CardORM.assigned_to_id == open_and_assigned_to.value,
                CardORM.is_completed.is_(False),
                CardORM.archived_at.is_(None),
            ).order_by(CardORM.due_date.nulls_last(), CardORM.created_at)
        if text:
            # shortcut: reads every accessible card; add a pg_trgm index once this is
            # slow, at some 100 000 cards in one workspace
            is_key = func.concat(BoardORM.key, "-", CardORM.number) == text.upper()
            in_title = and_(
                *(
                    CardORM.title.icontains(word, autoescape=True)
                    for word in text.split()
                )
            )
            anywhere = and_(
                *(
                    or_(
                        CardORM.title.icontains(word, autoescape=True),
                        CardORM.description.icontains(word, autoescape=True),
                    )
                    for word in text.split()
                )
            )
            stmt = stmt.where(or_(is_key, anywhere)).order_by(
                is_key.desc(), in_title.desc(), CardORM.updated_at.desc()
            )
        rows = await self._session.execute(stmt)
        return [
            FoundCard(self.map_to_entity(card), board_title, board_key, list_title)
            for card, board_title, board_key, list_title in rows
        ]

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


class SAViewRepository(
    BaseSARepository[SavedView, SavedViewORM, ViewID], IViewRepository
):
    orm_model = SavedViewORM

    def map_to_entity(self, model: SavedViewORM) -> SavedView:
        data = model.filter
        return SavedView(
            id=ViewID(model.id),
            board_id=BoardID(model.board_id),
            name=model.name,
            filter=CardFilter(
                text=data["text"],
                assignee_ids=tuple(
                    UserID(uuid.UUID(id)) for id in data["assignee_ids"]
                ),
                label_ids=tuple(LabelID(uuid.UUID(id)) for id in data["label_ids"]),
                types=tuple(CardType(value) for value in data["types"]),
                priorities=tuple(CardPriority(value) for value in data["priorities"]),
                due=DueFilter(data["due"]) if data["due"] else None,
            ),
        )

    def map_to_model(self, entity: SavedView) -> SavedViewORM:
        wanted = entity.filter
        return SavedViewORM(
            id=entity.id.value,
            board_id=entity.board_id.value,
            name=entity.name,
            filter={
                "text": wanted.text,
                "assignee_ids": [str(id) for id in wanted.assignee_ids],
                "label_ids": [str(id) for id in wanted.label_ids],
                "types": list(wanted.types),
                "priorities": list(wanted.priorities),
                "due": wanted.due,
            },
        )

    async def list_by_board(self, board_id: BoardID) -> list[SavedView]:
        rows = await self._session.scalars(
            select(SavedViewORM)
            .where(SavedViewORM.board_id == board_id.value)
            .order_by(SavedViewORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]


class SAWatcherRepository(IWatcherRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, card_id: CardID, user_ids: Iterable[UserID]) -> None:
        rows = [{"card_id": card_id.value, "user_id": id.value} for id in user_ids]
        if rows:
            await self._session.execute(
                insert(CardWatcherORM).values(rows).on_conflict_do_nothing()
            )

    async def remove(self, card_id: CardID, user_id: UserID) -> None:
        await self._session.execute(
            delete(CardWatcherORM).where(
                CardWatcherORM.card_id == card_id.value,
                CardWatcherORM.user_id == user_id.value,
            )
        )

    async def list_by_card(self, card_id: CardID) -> set[UserID]:
        rows = await self._session.scalars(
            select(CardWatcherORM.user_id).where(
                CardWatcherORM.card_id == card_id.value
            )
        )
        return {UserID(id) for id in rows}


class SALabelRepository(BaseSARepository[Label, LabelORM, LabelID], ILabelRepository):
    orm_model = LabelORM

    def map_to_entity(self, model: LabelORM) -> Label:
        return Label(
            id=LabelID(model.id),
            board_id=BoardID(model.board_id),
            name=model.name,
            color=model.color,
        )

    def map_to_model(self, entity: Label) -> LabelORM:
        model = LabelORM(id=entity.id.value, board_id=entity.board_id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: LabelORM, entity: Label) -> None:
        model.name = entity.name
        model.color = entity.color

    async def list_by_board(self, board_id: BoardID) -> list[Label]:
        rows = await self._session.scalars(
            select(LabelORM)
            .where(LabelORM.board_id == board_id.value)
            .order_by(LabelORM.name, LabelORM.id)
        )
        return [self.map_to_entity(row) for row in rows]


class SAChecklistRepository(
    BaseSARepository[ChecklistItem, ChecklistItemORM, ChecklistItemID],
    IChecklistRepository,
):
    orm_model = ChecklistItemORM

    def map_to_entity(self, model: ChecklistItemORM) -> ChecklistItem:
        return ChecklistItem(
            id=ChecklistItemID(model.id),
            card_id=CardID(model.card_id),
            title=model.title,
            position=model.position,
            is_done=model.is_done,
        )

    def map_to_model(self, entity: ChecklistItem) -> ChecklistItemORM:
        model = ChecklistItemORM(id=entity.id.value, card_id=entity.card_id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: ChecklistItemORM, entity: ChecklistItem) -> None:
        model.title = entity.title
        model.position = entity.position
        model.is_done = entity.is_done

    async def list_by_card(self, card_id: CardID) -> list[ChecklistItem]:
        rows = await self._session.scalars(
            select(ChecklistItemORM)
            .where(ChecklistItemORM.card_id == card_id.value)
            .order_by(ChecklistItemORM.position, ChecklistItemORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]


class SACommentRepository(
    BaseSARepository[Comment, CommentORM, CommentID], ICommentRepository
):
    orm_model = CommentORM

    def map_to_entity(self, model: CommentORM) -> Comment:
        return Comment(
            id=CommentID(model.id),
            card_id=CardID(model.card_id),
            author_id=UserID(model.author_id),
            body=model.body,
            created_at=model.created_at,
            edited_at=model.edited_at,
        )

    def map_to_model(self, entity: Comment) -> CommentORM:
        model = CommentORM(
            id=entity.id.value,
            card_id=entity.card_id.value,
            author_id=entity.author_id.value,
            created_at=entity.created_at,
        )
        self.update_model(model, entity)
        return model

    def update_model(self, model: CommentORM, entity: Comment) -> None:
        model.body = entity.body
        model.edited_at = entity.edited_at

    async def list_by_card(self, card_id: CardID) -> list[Comment]:
        rows = await self._session.scalars(
            select(CommentORM)
            .where(CommentORM.card_id == card_id.value)
            .order_by(CommentORM.created_at, CommentORM.id)
        )
        return [self.map_to_entity(row) for row in rows]


class SAAttachmentRepository(
    BaseSARepository[Attachment, AttachmentORM, AttachmentID], IAttachmentRepository
):
    orm_model = AttachmentORM

    def map_to_entity(self, model: AttachmentORM) -> Attachment:
        return Attachment(
            id=AttachmentID(model.id),
            card_id=CardID(model.card_id),
            uploaded_by_id=UserID(model.uploaded_by_id),
            filename=model.filename,
            content_type=model.content_type,
            size=model.size,
            storage_key=model.storage_key,
            created_at=model.created_at,
        )

    def map_to_model(self, entity: Attachment) -> AttachmentORM:
        return AttachmentORM(
            id=entity.id.value,
            card_id=entity.card_id.value,
            uploaded_by_id=entity.uploaded_by_id.value,
            filename=entity.filename,
            content_type=entity.content_type,
            size=entity.size,
            storage_key=entity.storage_key,
            created_at=entity.created_at,
        )

    async def list_by_card(self, card_id: CardID) -> list[Attachment]:
        return await self._list(
            select(AttachmentORM).where(AttachmentORM.card_id == card_id.value)
        )

    async def list_by_list(self, list_id: ListID) -> list[Attachment]:
        return await self._list(
            select(AttachmentORM)
            .join(CardORM, CardORM.id == AttachmentORM.card_id)
            .where(CardORM.list_id == list_id.value)
        )

    async def list_by_board(self, board_id: BoardID) -> list[Attachment]:
        return await self._list(
            select(AttachmentORM)
            .join(CardORM, CardORM.id == AttachmentORM.card_id)
            .where(CardORM.board_id == board_id.value)
        )

    async def _list(self, stmt: Select[AttachmentORM]) -> list[Attachment]:
        rows = await self._session.scalars(
            stmt.order_by(AttachmentORM.created_at, AttachmentORM.id)
        )
        return [self.map_to_entity(row) for row in rows]


class SAActivityRepository(
    BaseSARepository[Activity, ActivityORM, ActivityID], IActivityRepository
):
    orm_model = ActivityORM

    def map_to_entity(self, model: ActivityORM) -> Activity:
        return Activity(
            id=ActivityID(model.id),
            board_id=BoardID(model.board_id),
            card_id=CardID(model.card_id) if model.card_id else None,
            actor_id=UserID(model.actor_id),
            kind=ActivityKind(model.kind),
            data=model.data,
            created_at=model.created_at,
        )

    def map_to_model(self, entity: Activity) -> ActivityORM:
        return ActivityORM(
            id=entity.id.value,
            board_id=entity.board_id.value,
            card_id=entity.card_id.value if entity.card_id else None,
            actor_id=entity.actor_id.value,
            kind=entity.kind,
            data=entity.data,
            created_at=entity.created_at,
        )

    async def list_by_card(self, card_id: CardID, limit: int) -> list[Activity]:
        rows = await self._session.scalars(
            select(ActivityORM)
            .where(ActivityORM.card_id == card_id.value)
            .order_by(ActivityORM.created_at.desc(), ActivityORM.id)
            .limit(limit)
        )
        return [self.map_to_entity(row) for row in rows]
