from boards.application import access, history
from boards.application.commands import CreateCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.entities import Card
from boards.domain.enums import ActivityKind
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
            siblings = await self._uow.cards.list_by_list(board_list.id)
            card = Card.create(
                board_id=board_list.board_id,
                list_id=board_list.id,
                number=await self._uow.boards.take_card_number(board_list.board_id),
                title=cmd.title,
                description=cmd.description,
                position=next_position(siblings),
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
            )
            await self._uow.commit()
        return CardResultDTO.from_entity(card)
