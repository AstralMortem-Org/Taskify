from collections.abc import Iterable

from boards.application import access, history
from boards.application.changes import describe_changes
from boards.application.commands import EditCardCommand
from boards.application.exceptions import (
    AssigneeNotOnBoard,
    CardChanged,
    LabelNotOnBoard,
)
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO
from boards.domain.entities import Board, Card, Label
from boards.domain.enums import ActivityKind
from boards.domain.ids import LabelID
from notifications.domain.enums import NotificationKind
from shared.application.handlers import CommandHandler
from users.domain.ids import UserID


class EditCardCommandHandler(CommandHandler[EditCardCommand, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditCardCommand) -> CardResultDTO:
        async with self._uow:
            # Locked, or two saves at once would both see the version they expect.
            card, board = await access.get_card(
                self._uow, cmd.card_id, cmd.user_id, lock=True
            )
            access.require_on_board(card)
            if card.version != cmd.version:
                raise CardChanged({"card_id": str(card.id), "version": card.version})
            labels = await self._uow.labels.list_by_board(board.id)
            await self._check_assignee(card, board, cmd.fields.assigned_to_id)
            self._check_labels(labels, cmd.fields.label_ids)
            old = card.fields
            changed = card.edit(cmd.fields)
            if not changed:
                return CardResultDTO.from_entity(card)
            await self._uow.cards.update(card)
            await history.record(
                self._uow,
                card,
                board,
                cmd.user_id,
                ActivityKind.EDITED,
                changes=describe_changes(old, card.fields, changed, labels),
                addressed=self._newly_assigned(card, changed),
            )
            await self._uow.commit()
        return CardResultDTO.from_entity(card)

    def _newly_assigned(
        self, card: Card, changed: Iterable[str]
    ) -> dict[UserID, NotificationKind]:
        if card.assigned_to_id is None or "assigned_to_id" not in changed:
            return {}
        return {card.assigned_to_id: NotificationKind.ASSIGNED}

    async def _check_assignee(
        self, card: Card, board: Board, assignee: UserID | None
    ) -> None:
        # Only a new assignee is checked: a card may outlive a removed member's
        # access and must stay editable.
        if assignee is None or assignee == card.assigned_to_id:
            return
        if not await access.right_on(self._uow, board, assignee):
            raise AssigneeNotOnBoard({"user_id": str(assignee)})

    def _check_labels(self, labels: list[Label], wanted: frozenset[LabelID]) -> None:
        foreign = wanted - {label.id for label in labels}
        if foreign:
            raise LabelNotOnBoard({"label_ids": sorted(map(str, foreign))})
