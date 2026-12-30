from datetime import timedelta

from boards.application import history
from boards.application.commands import RemindDueCardsCommand
from boards.application.ports.uow import IBoardUnitOfWork
from notifications.domain.enums import NotificationKind
from shared.application.handlers import CommandHandler
from shared.domain import clock

AHEAD = timedelta(days=1)
BATCH = 200


class RemindDueCardsCommandHandler(CommandHandler[RemindDueCardsCommand, None]):
    """Tells the assignee and the watchers of a card, once per due date."""

    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: RemindDueCardsCommand) -> None:
        # shortcut: due dates have no time zone and are read as UTC, so a reminder is
        # some hours early or late; store the zone once that matters
        now = clock.now().replace(tzinfo=None)
        async with self._uow:
            for card in await self._uow.cards.claim_due(
                after=now, until=now + AHEAD, limit=BATCH
            ):
                board = await self._uow.boards.get(card.board_id)
                if board is None or card.due_date is None:
                    continue
                told = await self._uow.watchers.list_by_card(card.id)
                if card.assigned_to_id:
                    told.add(card.assigned_to_id)
                due = f"{card.due_date:%d %b, %H:%M}"
                await history.notify(
                    self._uow,
                    card,
                    board,
                    None,
                    dict.fromkeys(told, NotificationKind.DUE),
                    {
                        NotificationKind.DUE: (
                            f"{history.card_name(card, board)} is due {due}"
                        )
                    },
                )
            await self._uow.commit()
