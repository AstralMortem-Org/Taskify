from boards.application import access, history
from boards.application.commands import UnlinkCardsCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler


class UnlinkCardsCommandHandler(CommandHandler[UnlinkCardsCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UnlinkCardsCommand) -> None:
        async with self._uow:
            link, source, target, board = await access.get_link(
                self._uow, cmd.link_id, cmd.user_id
            )
            await self._uow.links.delete(link)
            await history.record_link(
                self._uow,
                link,
                source,
                target,
                board,
                cmd.user_id,
                ActivityKind.UNLINKED,
            )
            await self._uow.commit()
