from boards.application import access, planning
from boards.application.commands import CompleteSprintCommand
from boards.application.exceptions import WrongSprintStatus
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import SprintStatus
from shared.application.handlers import CommandHandler


class CompleteSprintCommandHandler(CommandHandler[CompleteSprintCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CompleteSprintCommand) -> None:
        async with self._uow:
            sprint, board, sprints = await access.get_sprint(
                self._uow, cmd.sprint_id, cmd.user_id, lock=True
            )
            if sprint.status is not SprintStatus.ACTIVE:
                raise WrongSprintStatus({"sprint_id": str(sprint.id)})
            target = (
                access.find_sprint(sprints, cmd.move_open_to)
                if cmd.move_open_to
                else None
            )
            if target and target.status is not SprintStatus.PLANNED:
                raise WrongSprintStatus({"sprint_id": str(target.id)})
            # First, so that reports can tell what was left at the end from what follows.
            sprint.complete()
            cards = await self._uow.cards.list_planned(board.id, sprint.id)
            await planning.move(
                self._uow,
                [card for card in cards if not card.is_completed],
                board,
                cmd.user_id,
                source=sprint,
                target=target,
                in_backlog=target is None,
            )
            await self._uow.sprints.update(sprint)
            await self._uow.commit()
