from boards.application import access
from boards.application.commands import AddCommentCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CommentResultDTO
from boards.domain.entities import Activity, Comment
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler


class AddCommentCommandHandler(CommandHandler[AddCommentCommand, CommentResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: AddCommentCommand) -> CommentResultDTO:
        async with self._uow:
            card, _ = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            comment = Comment.create(
                card_id=card.id, author_id=cmd.user_id, body=cmd.body
            )
            await self._uow.comments.add(comment)
            await self._uow.activities.add(
                Activity.record(
                    card,
                    cmd.user_id,
                    ActivityKind.COMMENTED,
                    comment_id=str(comment.id),
                )
            )
            await self._uow.commit()
        return CommentResultDTO.from_entity(comment)
