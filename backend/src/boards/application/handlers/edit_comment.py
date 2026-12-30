from boards.application import access
from boards.application.commands import EditCommentCommand
from boards.application.exceptions import CommentAuthorRequired
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CommentResultDTO
from shared.application.handlers import CommandHandler


class EditCommentCommandHandler(CommandHandler[EditCommentCommand, CommentResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditCommentCommand) -> CommentResultDTO:
        async with self._uow:
            comment, _ = await access.get_comment(
                self._uow, cmd.comment_id, cmd.user_id
            )
            if not comment.is_written_by(cmd.user_id):
                raise CommentAuthorRequired({"comment_id": str(comment.id)})
            comment.edit(cmd.body)
            await self._uow.comments.update(comment)
            await self._uow.commit()
        return CommentResultDTO.from_entity(comment)
