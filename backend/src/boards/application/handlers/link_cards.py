from boards.application import access, history
from boards.application.commands import LinkCardsCommand
from boards.application.exceptions import CardNotOnBoard, LinkExists, LinkMakesCycle
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import CardLink
from boards.domain.enums import ActivityKind
from boards.domain.links import is_known, makes_cycle
from shared.application.handlers import CommandHandler


class LinkCardsCommandHandler(CommandHandler[LinkCardsCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: LinkCardsCommand) -> None:
        async with self._uow:
            source, board = await access.get_card(self._uow, cmd.source_id, cmd.user_id)
            target = await self._uow.cards.get(cmd.target_id)
            if target is None or target.board_id != board.id:
                raise CardNotOnBoard({"card_id": str(cmd.target_id)})
            # Two links added at once could close a cycle together.
            await self._uow.boards.lock(board.id)
            links = await self._uow.links.list_by_board(board.id)
            link = CardLink.create(
                kind=cmd.kind, source_id=source.id, target_id=target.id
            )
            if is_known(links, link):
                raise LinkExists()
            if makes_cycle(links, link):
                raise LinkMakesCycle()
            await self._uow.links.add(link)
            await history.record_link(
                self._uow, link, source, target, board, cmd.user_id, ActivityKind.LINKED
            )
            await self._uow.commit()
