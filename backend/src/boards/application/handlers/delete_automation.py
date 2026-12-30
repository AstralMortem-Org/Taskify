from boards.application import access
from boards.application.commands import DeleteAutomationCommand
from boards.application.exceptions import AutomationNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import BoardRight
from shared.application.handlers import CommandHandler


class DeleteAutomationCommandHandler(CommandHandler[DeleteAutomationCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteAutomationCommand) -> None:
        async with self._uow:
            automation = await self._uow.automations.get(cmd.automation_id)
            if automation is None:
                raise AutomationNotFound({"automation_id": str(cmd.automation_id)})
            await access.get_board(
                self._uow, automation.board_id, cmd.user_id, BoardRight.MANAGE
            )
            await self._uow.automations.delete(automation)
            await self._uow.commit()
