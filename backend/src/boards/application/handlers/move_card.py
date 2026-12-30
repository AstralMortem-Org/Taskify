from typing import Any

from boards.application import access, automation, history, timers
from boards.application.commands import MoveCardCommand
from boards.application.exceptions import ListNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.enums import ActivityKind, Trigger
from boards.domain.ordering import place
from shared.application.handlers import CommandHandler


class MoveCardCommandHandler(CommandHandler[MoveCardCommand, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: MoveCardCommand) -> CardResultDTO:
        async with self._uow:
            card, board = await access.get_card(
                self._uow, cmd.card_id, cmd.user_id, lock=True
            )
            access.require_on_board(card)
            target = await self._uow.lists.get(cmd.list_id)
            if target is None or target.board_id != board.id:
                raise ListNotFound({"list_id": str(cmd.list_id)})
            siblings = await self._uow.cards.list_on_list(target.id)
            source = await self._uow.lists.get(card.list_id)
            was_completed = card.is_completed
            card.move(source, target)
            await self._uow.cards.update(card)
            await self._uow.cards.save_positions(place(siblings, card, cmd.position))
            if source is not None and source != target:
                moved: dict[str, Any] = {
                    "from": source.title,
                    "to": target.title,
                    "from_list_id": str(source.id),
                    "to_list_id": str(target.id),
                }
                if card.is_completed != was_completed:
                    moved["completed"] = card.is_completed
                await history.record(
                    self._uow, card, board, cmd.user_id, ActivityKind.MOVED, **moved
                )
                await automation.run(
                    self._uow,
                    card,
                    board,
                    cmd.user_id,
                    Trigger.CARD_MOVED,
                    target.id,
                )
                if moved.get("completed"):
                    await timers.stop_all(self._uow, card)
                    await automation.run(
                        self._uow, card, board, cmd.user_id, Trigger.CARD_COMPLETED
                    )
            await self._uow.commit()
        return CardResultDTO.from_entity(card)
