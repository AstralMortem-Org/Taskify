import asyncio

from boards.application import importing
from boards.application.commands import ImportBoardCommand
from boards.application.exceptions import ImportTooLarge
from boards.application.importing import ImportedBoard, ImportedCard
from boards.application.new_board import default_workspace, require_place
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.domain.entities import (
    Activity,
    Board,
    BoardList,
    Card,
    ChecklistItem,
    Comment,
    Label,
)
from boards.domain.enums import ActivityKind
from boards.domain.ids import LabelID
from shared.application.handlers import CommandHandler
from users.domain.ids import UserID
from workspaces.application.ports.uow import IWorkspaceUnitOfWork

MAX_IMPORT_BYTES = 20 * 1024 * 1024
_PLAIN_COLOR = "#3f3f46"


class ImportBoardCommandHandler(CommandHandler[ImportBoardCommand, BoardResultDTO]):
    """Always makes a new board, so nothing that exists can be spoilt."""

    def __init__(self, uow: IBoardUnitOfWork, workspaces_uow: IWorkspaceUnitOfWork):
        self._uow = uow
        self._workspaces_uow = workspaces_uow

    async def handle(self, cmd: ImportBoardCommand) -> BoardResultDTO:
        if len(cmd.data) > MAX_IMPORT_BYTES:
            raise ImportTooLarge({"max_bytes": MAX_IMPORT_BYTES})
        content = await asyncio.to_thread(importing.read, cmd.source, cmd.data)
        workspace_id = cmd.workspace_id or await default_workspace(
            self._workspaces_uow, cmd.user_id
        )
        async with self._uow:
            await require_place(self._uow, workspace_id, cmd.user_id)
            board = Board.create(
                workspace_id=workspace_id,
                owner_id=cmd.user_id,
                title=cmd.title or content.title,
            )
            await self._uow.boards.add(board)
            await self._uow.flush()
            await self._fill(board, content, cmd.user_id)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)

    async def _fill(
        self, board: Board, content: ImportedBoard, user_id: UserID
    ) -> None:
        lists = []
        for position, (title, category) in enumerate(content.lists):
            board_list = BoardList.create(
                board_id=board.id, title=title, position=position
            )
            board_list.edit(title=title, category=category, card_limit=None)
            await self._uow.lists.add(board_list)
            lists.append(board_list)
        labels: dict[str, LabelID] = {}
        for name, color in content.labels.items():
            label = Label.create(
                board_id=board.id, name=name, color=color or _PLAIN_COLOR
            )
            await self._uow.labels.add(label)
            labels[name] = label.id
        await self._uow.flush()

        number = await self._uow.boards.take_card_number(board.id, len(content.cards))
        cards = [
            self._make_card(item, lists[item.list_index], number + index, labels)
            for index, item in enumerate(content.cards)
        ]
        for card, item in zip(cards, content.cards):
            if item.parent_index is not None:
                card.parent_id = cards[item.parent_index].id
        for level in (2, 1, 0):  # parents before the cards that refer to them
            for card in cards:
                if card.type.level == level:
                    await self._uow.cards.add(card)
            await self._uow.flush()
        for card, item in zip(cards, content.cards):
            await self._add_details(card, item, user_id, lists[item.list_index].title)

    def _make_card(
        self,
        item: ImportedCard,
        board_list: BoardList,
        number: int,
        labels: dict[str, LabelID],
    ) -> Card:
        card = Card.create(
            board_id=board_list.board_id,
            board_list=board_list,
            number=number,
            title=item.title,
            description=item.description,
            position=number,
            type=item.type,
        )
        card.priority = item.priority
        card.label_ids = frozenset(labels[name] for name in item.labels)
        card.start_date = item.start_date
        card.due_date = item.due_date
        card.estimate = item.estimate
        card.is_completed = item.is_completed or board_list.is_done
        if item.is_archived:
            card.archive()
        return card

    async def _add_details(
        self, card: Card, item: ImportedCard, user_id: UserID, list_title: str
    ) -> None:
        for position, (title, is_done) in enumerate(item.checklist):
            entry = ChecklistItem.create(
                card_id=card.id, title=title, position=position
            )
            entry.is_done = is_done
            await self._uow.checklist.add(entry)
        for body in item.comments:
            await self._uow.comments.add(
                Comment.create(card_id=card.id, author_id=user_id, body=body)
            )
        # Straight into the history: nobody watches a card that did not exist.
        await self._uow.activities.add(
            Activity.record(
                card,
                user_id,
                ActivityKind.CREATED,
                list=list_title,
                # Not when it was finished: that day is not known, so reports skip it.
                imported=True,
            )
        )
