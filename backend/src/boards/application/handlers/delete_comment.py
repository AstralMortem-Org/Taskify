from boards.application import access
from boards.application.commands import DeleteCommentCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteCommentCommandHandler(CommandHandler[DeleteCommentCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteCommentCommand) -> None:
        async with self._uow:
            comment, board = await access.get_comment(
                self._uow, cmd.comment_id, cmd.user_id
            )
            if not comment.is_written_by(cmd.user_id):
                await access.require_manager(self._uow, board, cmd.user_id)
            await self._uow.comments.delete(comment)
            await self._uow.commit()
