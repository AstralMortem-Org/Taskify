from boards.application import access
from boards.application.commands import EditCardCommand
from boards.application.exceptions import AssigneeNotOnBoard
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.entities import Board, Card
from shared.application.handlers import CommandHandler
from users.domain.ids import UserID


class EditCardCommandHandler(CommandHandler[EditCardCommand, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditCardCommand) -> CardResultDTO:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            self._check_assignee(card, board, cmd.assigned_to_id)
            card.edit(
                title=cmd.title,
                description=cmd.description,
                assigned_to_id=cmd.assigned_to_id,
                due_date=cmd.due_date,
                is_completed=cmd.is_completed,
            )
            await self._uow.cards.update(card)
            await self._uow.commit()
        return CardResultDTO.from_entity(card)

    def _check_assignee(
        self, card: Card, board: Board, assignee: UserID | None
    ) -> None:
        # Only a new assignee is checked: a card may outlive a removed member's
        # access and must stay editable.
        if assignee is None or assignee == card.assigned_to_id:
            return
        if not board.is_accessible_by(assignee):
            raise AssigneeNotOnBoard({"user_id": str(assignee)})
