from boards.application import access
from boards.application.commands import AddChecklistItemCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import ChecklistItemResultDTO
from boards.domain.entities import ChecklistItem
from boards.domain.ordering import next_position
from shared.application.handlers import CommandHandler


class AddChecklistItemCommandHandler(
    CommandHandler[AddChecklistItemCommand, ChecklistItemResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: AddChecklistItemCommand) -> ChecklistItemResultDTO:
        async with self._uow:
            card, _ = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            siblings = await self._uow.checklist.list_by_card(card.id)
            item = ChecklistItem.create(
                card_id=card.id, title=cmd.title, position=next_position(siblings)
            )
            await self._uow.checklist.add(item)
            await self._uow.commit()
        return ChecklistItemResultDTO.from_entity(item)
