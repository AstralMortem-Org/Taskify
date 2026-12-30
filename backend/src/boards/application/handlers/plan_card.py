from boards.application import access, planning
from boards.application.commands import PlanCardCommand
from boards.application.exceptions import WrongSprintStatus
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import CardType, SprintStatus
from shared.application.handlers import CommandHandler


class PlanCardCommandHandler(CommandHandler[PlanCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: PlanCardCommand) -> None:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            access.require_on_board(card)
            await self._uow.boards.lock(board.id)  # the sprint must not end meanwhile
            sprints = await self._uow.sprints.list_by_board(board.id)
            target = (
                access.find_sprint(sprints, cmd.sprint_id) if cmd.sprint_id else None
            )
            if target and target.status is SprintStatus.COMPLETED:
                raise WrongSprintStatus({"sprint_id": str(target.id)})
            family = [card]
            if card.type is not CardType.EPIC:
                family += [
                    child
                    for child in await self._uow.cards.list_children(card.id)
                    if (child.sprint_id, child.in_backlog)
                    == (card.sprint_id, card.in_backlog)
                ]
            await planning.move(
                self._uow,
                family,
                board,
                cmd.user_id,
                source=next((s for s in sprints if s.id == card.sprint_id), None),
                target=target,
                in_backlog=cmd.in_backlog,
                position=cmd.position,
            )
            await self._uow.commit()
