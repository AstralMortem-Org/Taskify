import uuid
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from boards.domain.entities import (
    Activity,
    Attachment,
    Automation,
    Board,
    BoardList,
    Card,
    CardFilter,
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
from boards.domain.enums import (
    ActivityKind,
    AutomatedAction,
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
from boards.infrastructure.orm import (
    ActivityORM,
    AttachmentORM,
    AutomationORM,
    BoardMemberORM,
    BoardORM,
    CardLabelORM,
    CardLinkORM,
    CardORM,
    CardTimerORM,
    CardWatcherORM,
    ChecklistItemORM,
    CommentORM,
    DevLinkORM,
    GitHubConnectionORM,
    LabelORM,
    ListORM,
    SavedViewORM,
    SprintORM,
    WebhookDeliveryORM,
    WebhookORM,
    WorklogORM,
)
from shared.domain import clock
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
            background_image=model.background_image,
            owner_id=UserID(model.owner_id),
            is_public=bool(model.is_public),
            public_hash=model.public_hash,
            hidden_card_fields=frozenset(map(CardField, model.hidden_card_fields)),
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
        model.background_image = entity.background_image
        model.is_public = entity.is_public
        model.public_hash = entity.public_hash
        model.hidden_card_fields = sorted(entity.hidden_card_fields)

        existing = {member.user_id: member for member in model.members}
        members = []
        for user_id, role in entity.members.items():
            member = existing.get(user_id.value) or BoardMemberORM(
                user_id=user_id.value
            )
            member.role = role
            members.append(member)
        model.members = members

    async def take_card_number(self, board_id: BoardID, count: int = 1) -> int:
        following = await self._session.scalar(
            update(BoardORM)
            .where(BoardORM.id == board_id.value)
            # Not an edit of the board: it must not climb the list of boards.
            .values(
                next_card_number=BoardORM.next_card_number + count,
                updated_at=BoardORM.updated_at,
            )
            .returning(BoardORM.next_card_number)
            .execution_options(synchronize_session=False)
        )
        assert following is not None  # callers have just loaded the board
        return following - count

    async def lock(self, board_id: BoardID) -> None:
        # The weaker lock lets others add cards, which refer to the board.
        await self._session.execute(
            select(BoardORM.id)
            .where(BoardORM.id == board_id.value)
            .with_for_update(key_share=True)
        )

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
            category=ListCategory(model.category),
            card_limit=model.card_limit,
        )

    def map_to_model(self, entity: BoardList) -> ListORM:
        model = ListORM(id=entity.id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: ListORM, entity: BoardList) -> None:
        model.board_id = entity.board_id.value
        model.title = entity.title
        model.position = entity.position
        model.category = entity.category
        model.card_limit = entity.card_limit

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


def _is_on_board() -> ColumnElement[bool]:
    active = select(SprintORM.id).where(SprintORM.status == SprintStatus.ACTIVE)
    return or_(
        and_(CardORM.sprint_id.is_(None), CardORM.in_backlog.is_(False)),
        CardORM.sprint_id.in_(active),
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
            start_date=model.start_date,
            due_date=model.due_date,
            is_completed=model.is_completed,
            archived_at=model.archived_at,
            estimate=model.estimate,
            parent_id=CardID(model.parent_id) if model.parent_id else None,
            sprint_id=SprintID(model.sprint_id) if model.sprint_id else None,
            in_backlog=model.in_backlog,
            rank=model.rank,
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
        model.start_date = entity.start_date
        model.due_date = entity.due_date
        model.is_completed = entity.is_completed
        model.archived_at = entity.archived_at
        model.estimate = entity.estimate
        model.parent_id = entity.parent_id.value if entity.parent_id else None
        model.sprint_id = entity.sprint_id.value if entity.sprint_id else None
        model.in_backlog = entity.in_backlog
        model.rank = entity.rank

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
        child, blocker = aliased(CardORM), aliased(CardORM)
        queries = (
            select(CommentORM.card_id, func.count().label("comments")),
            select(AttachmentORM.card_id, func.count().label("attachments")),
            select(
                ChecklistItemORM.card_id,
                func.count().label("checklist_total"),
                func.count().filter(ChecklistItemORM.is_done).label("checklist_done"),
            ),
            select(
                child.parent_id.label("card_id"),
                func.count().label("subtasks_total"),
                func.count().filter(child.is_completed).label("subtasks_done"),
            ).where(child.archived_at.is_(None)),
            select(
                CardLinkORM.target_id.label("card_id"),
                func.count().label("blocked_by"),
            )
            .join(blocker, blocker.id == CardLinkORM.source_id)
            .where(
                CardLinkORM.kind == LinkKind.BLOCKS,
                blocker.is_completed.is_(False),
                blocker.archived_at.is_(None),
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
        return await self._list(CardORM.board_id == board_id.value, archived=None)

    async def list_on_board(self, board_id: BoardID) -> list[Card]:
        return await self._list(CardORM.board_id == board_id.value, _is_on_board())

    async def list_on_list(self, list_id: ListID) -> list[Card]:
        return await self._list(CardORM.list_id == list_id.value, _is_on_board())

    async def list_by_list(self, list_id: ListID) -> list[Card]:
        return await self._list(CardORM.list_id == list_id.value, archived=None)

    async def list_by_ids(self, ids: Iterable[CardID]) -> list[Card]:
        wanted = [id.value for id in ids]
        if not wanted:
            return []
        return await self._list(CardORM.id.in_(wanted), archived=None)

    async def get_by_number(self, board_id: BoardID, number: int) -> Card | None:
        found = await self._list(
            CardORM.board_id == board_id.value, CardORM.number == number, archived=None
        )
        return found[0] if found else None

    async def list_children(self, parent_id: CardID) -> list[Card]:
        return await self._list(
            CardORM.parent_id == parent_id.value, order=[CardORM.number]
        )

    async def list_epics(self, board_id: BoardID) -> list[Card]:
        return await self._list(
            CardORM.board_id == board_id.value,
            CardORM.type == CardType.EPIC,
            order=[CardORM.number],
        )

    async def list_to_plan(self, board_id: BoardID) -> list[Card]:
        completed = select(SprintORM.id).where(
            SprintORM.board_id == board_id.value,
            SprintORM.status == SprintStatus.COMPLETED,
        )
        return await self._list(
            CardORM.board_id == board_id.value,
            or_(CardORM.sprint_id.is_(None), CardORM.sprint_id.not_in(completed)),
            order=[CardORM.rank, CardORM.number],
        )

    async def list_planned(
        self, board_id: BoardID, sprint_id: SprintID | None, *, in_backlog: bool = False
    ) -> list[Card]:
        return await self._list(
            CardORM.board_id == board_id.value,
            CardORM.sprint_id == (sprint_id.value if sprint_id else None),
            CardORM.in_backlog.is_(in_backlog),
            order=[CardORM.rank, CardORM.number],
        )

    async def list_archived(self, board_id: BoardID) -> list[Card]:
        return await self._list(
            CardORM.board_id == board_id.value,
            archived=True,
            order=[CardORM.archived_at.desc()],
        )

    async def _list(
        self,
        *conditions: ColumnElement[bool],
        archived: bool | None = False,
        order: Sequence[Any] = (CardORM.position, CardORM.created_at),
    ) -> list[Card]:
        """``archived=None`` stands for both."""
        stmt = select(CardORM).where(*conditions).order_by(*order)
        if archived is not None:
            stmt = stmt.where(CardORM.archived_at.is_not(None).is_(archived))
        rows = await self._session.scalars(stmt)
        return [self.map_to_entity(row) for row in rows]

    async def save_plan(self, cards: Sequence[Card]) -> None:
        if cards:
            await self._session.execute(
                update(CardORM),
                [
                    {
                        "id": card.id.value,
                        "sprint_id": card.sprint_id.value if card.sprint_id else None,
                        "in_backlog": card.in_backlog,
                        "rank": card.rank,
                    }
                    for card in cards
                ],
            )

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
                parent_ids=tuple(  # views saved before epics have none
                    CardID(uuid.UUID(id)) for id in data.get("parent_ids", ())
                ),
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
                "parent_ids": [str(id) for id in wanted.parent_ids],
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


class SASprintRepository(
    BaseSARepository[Sprint, SprintORM, SprintID], ISprintRepository
):
    orm_model = SprintORM

    def map_to_entity(self, model: SprintORM) -> Sprint:
        return Sprint(
            id=SprintID(model.id),
            board_id=BoardID(model.board_id),
            name=model.name,
            goal=model.goal,
            start_date=model.start_date,
            end_date=model.end_date,
            status=SprintStatus(model.status),
            started_at=model.started_at,
            completed_at=model.completed_at,
        )

    def map_to_model(self, entity: Sprint) -> SprintORM:
        model = SprintORM(id=entity.id.value, board_id=entity.board_id.value)
        self.update_model(model, entity)
        return model

    def update_model(self, model: SprintORM, entity: Sprint) -> None:
        model.name = entity.name
        model.goal = entity.goal
        model.start_date = entity.start_date
        model.end_date = entity.end_date
        model.status = entity.status
        model.started_at = entity.started_at
        model.completed_at = entity.completed_at

    async def list_by_board(self, board_id: BoardID) -> list[Sprint]:
        rows = await self._session.scalars(
            select(SprintORM)
            .where(SprintORM.board_id == board_id.value)
            .order_by(SprintORM.created_at)
            .execution_options(populate_existing=True)
        )
        return [self.map_to_entity(row) for row in rows]


class SALinkRepository(
    BaseSARepository[CardLink, CardLinkORM, LinkID], ILinkRepository
):
    orm_model = CardLinkORM

    def map_to_entity(self, model: CardLinkORM) -> CardLink:
        return CardLink(
            id=LinkID(model.id),
            kind=LinkKind(model.kind),
            source_id=CardID(model.source_id),
            target_id=CardID(model.target_id),
        )

    def map_to_model(self, entity: CardLink) -> CardLinkORM:
        return CardLinkORM(
            id=entity.id.value,
            kind=entity.kind,
            source_id=entity.source_id.value,
            target_id=entity.target_id.value,
        )

    async def list_by_card(self, card_id: CardID) -> list[CardLink]:
        return await self._list(
            or_(
                CardLinkORM.source_id == card_id.value,
                CardLinkORM.target_id == card_id.value,
            )
        )

    async def list_by_board(self, board_id: BoardID) -> list[CardLink]:
        return await self._list(CardORM.board_id == board_id.value)

    async def _list(self, condition: ColumnElement[bool]) -> list[CardLink]:
        rows = await self._session.scalars(
            select(CardLinkORM)
            .join(CardORM, CardORM.id == CardLinkORM.source_id)
            .where(condition)
            .order_by(CardLinkORM.created_at)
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


class SAWorklogRepository(
    BaseSARepository[Worklog, WorklogORM, WorklogID], IWorklogRepository
):
    orm_model = WorklogORM

    def map_to_entity(self, model: WorklogORM) -> Worklog:
        return Worklog(
            id=WorklogID(model.id),
            card_id=CardID(model.card_id),
            author_id=UserID(model.author_id),
            day=model.day,
            minutes=model.minutes,
            note=model.note,
            created_at=model.created_at,
        )

    def map_to_model(self, entity: Worklog) -> WorklogORM:
        return WorklogORM(
            id=entity.id.value,
            card_id=entity.card_id.value,
            author_id=entity.author_id.value,
            day=entity.day,
            minutes=entity.minutes,
            note=entity.note,
            created_at=entity.created_at,
        )

    async def list_by_card(self, card_id: CardID) -> list[Worklog]:
        rows = await self._session.scalars(
            select(WorklogORM)
            .where(WorklogORM.card_id == card_id.value)
            .order_by(WorklogORM.day, WorklogORM.created_at, WorklogORM.id)
        )
        return [self.map_to_entity(row) for row in rows]

    async def sum_by_day(
        self,
        workspace_id: WorkspaceID,
        start: date,
        end: date,
        author_id: UserID | None = None,
    ) -> list[DayTime]:
        stmt = (
            select(WorklogORM.author_id, WorklogORM.day, func.sum(WorklogORM.minutes))
            .where(*self._within(workspace_id, start, end))
            .join(CardORM, CardORM.id == WorklogORM.card_id)
            .join(BoardORM, BoardORM.id == CardORM.board_id)
            .group_by(WorklogORM.author_id, WorklogORM.day)
            .order_by(WorklogORM.day, WorklogORM.author_id)
        )
        if author_id is not None:
            stmt = stmt.where(WorklogORM.author_id == author_id.value)
        rows = await self._session.execute(stmt)
        return [DayTime(UserID(id), day, minutes) for id, day, minutes in rows]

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
        minutes = func.sum(WorklogORM.minutes)
        rows = await self._session.execute(
            select(BoardORM.id, BoardORM.key, CardORM.number, CardORM.title, minutes)
            .join(CardORM, CardORM.board_id == BoardORM.id)
            .join(WorklogORM, WorklogORM.card_id == CardORM.id)
            .where(
                *self._within(workspace_id, start, end),
                WorklogORM.author_id == author_id.value,
                _accessible(seen_by, roles),
            )
            .group_by(BoardORM.id, CardORM.id)
            .order_by(minutes.desc(), CardORM.id)
            .limit(limit)
        )
        return [
            CardTime(BoardID(id), key, number, title, total)
            for id, key, number, title, total in rows
        ]

    def _within(
        self, workspace_id: WorkspaceID, start: date, end: date
    ) -> list[ColumnElement[bool]]:
        return [
            BoardORM.workspace_id == workspace_id.value,
            WorklogORM.day >= start,
            WorklogORM.day < end,
        ]


class SATimerRepository(ITimerRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _map(self, model: CardTimerORM) -> Timer:
        return Timer(
            card_id=CardID(model.card_id),
            user_id=UserID(model.user_id),
            seconds=model.seconds,
            started_at=model.started_at,
        )

    async def get(self, card_id: CardID, user_id: UserID) -> Timer | None:
        model = await self._session.get(CardTimerORM, (user_id.value, card_id.value))
        return self._map(model) if model else None

    async def save(self, timer: Timer) -> None:
        state = {"seconds": timer.seconds, "started_at": timer.started_at}
        # An upsert, as two tabs may start the same timer at once.
        await self._session.execute(
            insert(CardTimerORM)
            .values(user_id=timer.user_id.value, card_id=timer.card_id.value, **state)
            .on_conflict_do_update(index_elements=["user_id", "card_id"], set_=state)
        )

    async def delete(self, card_id: CardID, user_id: UserID) -> None:
        await self._session.execute(
            delete(CardTimerORM).where(
                CardTimerORM.card_id == card_id.value,
                CardTimerORM.user_id == user_id.value,
            )
        )

    async def list_running(self, card_id: CardID) -> list[Timer]:
        rows = await self._session.scalars(
            select(CardTimerORM).where(
                CardTimerORM.card_id == card_id.value,
                CardTimerORM.started_at.is_not(None),
            )
        )
        return [self._map(row) for row in rows]

    async def list_by_user(self, user_id: UserID) -> list[Timer]:
        rows = await self._session.scalars(
            select(CardTimerORM)
            .where(CardTimerORM.user_id == user_id.value)
            .order_by(CardTimerORM.created_at, CardTimerORM.card_id)
        )
        return [self._map(row) for row in rows]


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

    async def list_by_cards(self, card_ids: Iterable[CardID]) -> list[Activity]:
        return await self._list(ActivityORM.card_id.in_([id.value for id in card_ids]))

    async def list_by_board(self, board_id: BoardID, since: datetime) -> list[Activity]:
        return await self._list(
            ActivityORM.board_id == board_id.value, ActivityORM.created_at >= since
        )

    async def _list(self, *conditions: ColumnElement[bool]) -> list[Activity]:
        rows = await self._session.scalars(
            select(ActivityORM).where(*conditions).order_by(ActivityORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]


class SADevLinkRepository(
    BaseSARepository[DevLink, DevLinkORM, DevLinkID], IDevLinkRepository
):
    orm_model = DevLinkORM

    def map_to_entity(self, model: DevLinkORM) -> DevLink:
        return DevLink(
            id=DevLinkID(model.id),
            card_id=CardID(model.card_id),
            kind=DevLinkKind(model.kind),
            url=model.url,
            title=model.title,
            state=PullRequestState(model.state) if model.state else None,
        )

    def map_to_model(self, entity: DevLink) -> DevLinkORM:
        model = DevLinkORM(
            id=entity.id.value,
            card_id=entity.card_id.value,
            kind=entity.kind,
            url=entity.url,
        )
        self.update_model(model, entity)
        return model

    def update_model(self, model: DevLinkORM, entity: DevLink) -> None:
        model.title = entity.title
        model.state = entity.state

    async def list_by_card(self, card_id: CardID) -> list[DevLink]:
        rows = await self._session.scalars(
            select(DevLinkORM)
            .where(DevLinkORM.card_id == card_id.value)
            .order_by(DevLinkORM.created_at.desc())
        )
        return [self.map_to_entity(row) for row in rows]


class SAGitHubConnectionRepository(
    BaseSARepository[GitHubConnection, GitHubConnectionORM, GitHubConnectionID],
    IGitHubConnectionRepository,
):
    orm_model = GitHubConnectionORM

    def map_to_entity(self, model: GitHubConnectionORM) -> GitHubConnection:
        return GitHubConnection(
            id=GitHubConnectionID(model.id),
            board_id=BoardID(model.board_id),
            created_by_id=UserID(model.created_by_id),
        )

    def map_to_model(self, entity: GitHubConnection) -> GitHubConnectionORM:
        return GitHubConnectionORM(
            id=entity.id.value,
            board_id=entity.board_id.value,
            created_by_id=entity.created_by_id.value,
        )

    async def get_by_board(self, board_id: BoardID) -> GitHubConnection | None:
        model = await self._session.scalar(
            select(GitHubConnectionORM).where(
                GitHubConnectionORM.board_id == board_id.value
            )
        )
        return self.map_to_entity(model) if model else None


class SAAutomationRepository(
    BaseSARepository[Automation, AutomationORM, AutomationID], IAutomationRepository
):
    orm_model = AutomationORM

    def map_to_entity(self, model: AutomationORM) -> Automation:
        return Automation(
            id=AutomationID(model.id),
            board_id=BoardID(model.board_id),
            trigger=Trigger(model.trigger),
            trigger_list_id=(
                ListID(model.trigger_list_id) if model.trigger_list_id else None
            ),
            action=AutomatedAction(model.action),
            value=model.value,
        )

    def map_to_model(self, entity: Automation) -> AutomationORM:
        return AutomationORM(
            id=entity.id.value,
            board_id=entity.board_id.value,
            trigger=entity.trigger,
            trigger_list_id=(
                entity.trigger_list_id.value if entity.trigger_list_id else None
            ),
            action=entity.action,
            value=entity.value,
        )

    async def list_by_board(self, board_id: BoardID) -> list[Automation]:
        rows = await self._session.scalars(
            select(AutomationORM)
            .where(AutomationORM.board_id == board_id.value)
            .order_by(AutomationORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]


# How long to wait after each failed try; the last one gives up.
_WAITS = [timedelta(minutes=minutes) for minutes in (1, 5, 30, 120, 120)]


class SAWebhookRepository(
    BaseSARepository[Webhook, WebhookORM, WebhookID], IWebhookRepository
):
    orm_model = WebhookORM

    def map_to_entity(self, model: WebhookORM) -> Webhook:
        return Webhook(
            id=WebhookID(model.id),
            board_id=BoardID(model.board_id),
            url=model.url,
            last_sent_at=model.last_sent_at,
            last_status=model.last_status,
            last_error=model.last_error,
        )

    def map_to_model(self, entity: Webhook) -> WebhookORM:
        return WebhookORM(
            id=entity.id.value, board_id=entity.board_id.value, url=entity.url
        )

    async def list_by_board(self, board_id: BoardID) -> list[Webhook]:
        rows = await self._session.scalars(
            select(WebhookORM)
            .where(WebhookORM.board_id == board_id.value)
            .order_by(WebhookORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def enqueue(self, board_id: BoardID, payload: dict[str, Any]) -> None:
        for webhook in await self.list_by_board(board_id):
            self._session.add(
                WebhookDeliveryORM(
                    webhook_id=webhook.id.value, payload=payload, due_at=clock.now()
                )
            )

    async def claim(self, limit: int) -> list[Delivery]:
        now = clock.now()
        # Left behind by a worker that died during the last try.
        await self._session.execute(
            delete(WebhookDeliveryORM).where(
                WebhookDeliveryORM.tries >= len(_WAITS),
                WebhookDeliveryORM.due_at <= now,
            )
        )
        rows = await self._session.execute(
            select(WebhookDeliveryORM, WebhookORM.url)
            .join(WebhookORM, WebhookORM.id == WebhookDeliveryORM.webhook_id)
            .where(WebhookDeliveryORM.due_at <= now)
            .order_by(WebhookDeliveryORM.due_at)
            .limit(limit)
            .with_for_update(skip_locked=True, of=WebhookDeliveryORM)
        )
        claimed = []
        for model, url in rows:
            model.due_at = now + _WAITS[model.tries]
            model.tries += 1
            claimed.append(
                Delivery(
                    id=model.id,
                    webhook_id=WebhookID(model.webhook_id),
                    url=url,
                    payload=model.payload,
                    is_last_try=model.tries >= len(_WAITS),
                )
            )
        return claimed

    async def settle(
        self, delivery: Delivery, *, status: int | None, error: str | None
    ) -> None:
        await self._session.execute(
            update(WebhookORM)
            .where(WebhookORM.id == delivery.webhook_id.value)
            .values(last_sent_at=clock.now(), last_status=status, last_error=error)
        )
        if error is None or delivery.is_last_try:
            await self._session.execute(
                delete(WebhookDeliveryORM).where(WebhookDeliveryORM.id == delivery.id)
            )
