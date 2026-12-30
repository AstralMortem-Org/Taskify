from boards.application import access, automation, history
from boards.application.commands import CreateCardCommand
from boards.application.exceptions import WrongSprintStatus
from boards.application.hierarchy import get_parent
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.entities import Board, Card
from boards.domain.enums import ActivityKind, CardType, SprintStatus, Trigger
from boards.domain.ids import SprintID
from boards.domain.ordering import next_position
from shared.application.handlers import CommandHandler


class CreateCardCommandHandler(CommandHandler[CreateCardCommand, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateCardCommand) -> CardResultDTO:
        async with self._uow:
            board_list, board = await access.get_list(
                self._uow, cmd.list_id, cmd.user_id
            )
            parent = (
                await get_parent(self._uow, board.id, cmd.type, cmd.parent_id)
                if cmd.parent_id
                else None
            )
            sprint_id, in_backlog = await self._where(cmd, board, parent)
            siblings = await self._uow.cards.list_on_list(board_list.id)
            card = Card.create(
                board_id=board_list.board_id,
                board_list=board_list,
                number=await self._uow.boards.take_card_number(board_list.board_id),
                title=cmd.title,
                description=cmd.description,
                position=next_position(siblings),
                type=cmd.type,
                parent_id=cmd.parent_id,
                sprint_id=sprint_id,
                in_backlog=in_backlog,
            )
            await self._uow.cards.add(card)
            await self._uow.flush()  # the activity refers to the card
            await self._uow.watchers.add(card.id, [cmd.user_id])
            await history.record(
                self._uow,
                card,
                board,
                cmd.user_id,
                ActivityKind.CREATED,
                list=board_list.title,
                list_id=str(board_list.id),
                completed=card.is_completed,
                sprint_id=str(sprint_id) if sprint_id else None,
            )
            await automation.run(
                self._uow, card, board, cmd.user_id, Trigger.CARD_CREATED
            )
            await self._uow.commit()
        return CardResultDTO.from_entity(card)

    async def _where(
        self, cmd: CreateCardCommand, board: Board, parent: Card | None
    ) -> tuple[SprintID | None, bool]:
        if parent and cmd.type is CardType.SUBTASK:
            return parent.sprint_id, parent.in_backlog
        if cmd.in_backlog:
            return None, True
        sprints = await self._uow.sprints.list_by_board(board.id)
        if cmd.sprint_id:
            if access.find_sprint(sprints, cmd.sprint_id).status is (
                SprintStatus.COMPLETED
            ):
                raise WrongSprintStatus({"sprint_id": str(cmd.sprint_id)})
            return cmd.sprint_id, False
        active = (item.id for item in sprints if item.status is SprintStatus.ACTIVE)
        return next(active, None), False
