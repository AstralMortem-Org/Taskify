from typing import Any

from boards.application import access, history
from boards.application.commands import ArchiveCardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import ActivityKind, SprintStatus
from boards.domain.ordering import next_position
from shared.application.handlers import CommandHandler


class ArchiveCardCommandHandler(CommandHandler[ArchiveCardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: ArchiveCardCommand) -> None:
        async with self._uow:
            card, board = await access.get_card(
                self._uow, cmd.card_id, cmd.user_id, lock=True
            )
            if (card.archived_at is not None) == cmd.archive:
                return
            data: dict[str, Any] = {}
            if cmd.archive:
                card.archive()
            else:
                sprint = (
                    await self._uow.sprints.get(card.sprint_id)
                    if card.sprint_id
                    else None
                )
                if sprint and sprint.status is SprintStatus.COMPLETED:
                    data = {"from_sprint_id": str(sprint.id), "to_sprint_id": None}
                    card.plan(None)  # its sprint is over, nobody would see it there
                siblings = await self._uow.cards.list_on_list(card.list_id)
                card.restore(next_position(siblings))
            await self._uow.cards.update(card)
            await history.record(
                self._uow,
                card,
                board,
                cmd.user_id,
                ActivityKind.ARCHIVED if cmd.archive else ActivityKind.RESTORED,
                **data,
            )
            await self._uow.commit()
