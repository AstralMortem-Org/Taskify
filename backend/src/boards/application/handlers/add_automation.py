from boards.application import access
from boards.application.commands import AddAutomationCommand
from boards.application.exceptions import InvalidAutomation, TooManyIntegrations
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import AutomationResultDTO
from boards.domain.entities import Automation, Board
from boards.domain.enums import AutomatedAction, BoardRight, CardPriority, Trigger
from boards.domain.ids import AutomationID
from shared.application.handlers import CommandHandler

MOST = 50  # rules run while people wait


class AddAutomationCommandHandler(
    CommandHandler[AddAutomationCommand, AutomationResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: AddAutomationCommand) -> AutomationResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, cmd.board_id, cmd.user_id, BoardRight.MANAGE
            )
            await self._check(cmd, board)
            if len(await self._uow.automations.list_by_board(board.id)) >= MOST:
                raise TooManyIntegrations({"most": MOST})
            automation = Automation(
                id=AutomationID(),
                board_id=board.id,
                trigger=cmd.trigger,
                trigger_list_id=cmd.trigger_list_id,
                action=cmd.action,
                value=cmd.value,
            )
            await self._uow.automations.add(automation)
            await self._uow.commit()
        return AutomationResultDTO.from_entity(automation)

    async def _check(self, cmd: AddAutomationCommand, board: Board) -> None:
        lists = {str(item.id) for item in await self._uow.lists.list_by_board(board.id)}
        if cmd.trigger is Trigger.CARD_MOVED:
            is_valid = str(cmd.trigger_list_id) in lists
        else:
            is_valid = cmd.trigger_list_id is None
        known: set[str | None]
        match cmd.action:
            case AutomatedAction.MOVE:
                known = set(lists)
            case AutomatedAction.ASSIGN:
                known = {str(id) for id in await access.list_people(self._uow, board)}
            case AutomatedAction.ADD_LABEL:
                labels = await self._uow.labels.list_by_board(board.id)
                known = {str(label.id) for label in labels}
            case AutomatedAction.SET_PRIORITY:
                known = set(CardPriority)
            case AutomatedAction.COMPLETE:
                known = {None}
        if not is_valid or cmd.value not in known:
            raise InvalidAutomation()
