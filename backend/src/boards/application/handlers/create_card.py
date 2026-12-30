from boards.application import access
from boards.application.commands import CreateCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.entities import Card
from boards.domain.ordering import next_position
from shared.application.handlers import CommandHandler


class CreateCardCommandHandler(CommandHandler[CreateCardCommand, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateCardCommand) -> CardResultDTO:
        async with self._uow:
            board_list, _ = await access.get_list(self._uow, cmd.list_id, cmd.user_id)
            siblings = await self._uow.cards.list_by_list(board_list.id)
            card = Card.create(
                list_id=board_list.id,
                title=cmd.title,
                description=cmd.description,
                position=next_position(siblings),
            )
            await self._uow.cards.add(card)
            await self._uow.commit()
        return CardResultDTO.from_entity(card)
