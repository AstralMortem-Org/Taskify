import re

from boards.application import access, history
from boards.application.commands import AddCommentCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CommentResultDTO
from boards.domain.entities import Board, Comment
from boards.domain.enums import ActivityKind
from notifications.domain.enums import NotificationKind
from shared.application.handlers import CommandHandler
from users.application.ports.uow import IUserUnitOfWork
from users.domain.ids import UserID

# The same as in frontend/app/utils/card.ts, which highlights them.
_MENTION = re.compile(r"@([^\s@,;:!?()]*[^\s@,;:!?().])")


class AddCommentCommandHandler(CommandHandler[AddCommentCommand, CommentResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, cmd: AddCommentCommand) -> CommentResultDTO:
        async with self._uow:
            card, board = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            comment = Comment.create(
                card_id=card.id, author_id=cmd.user_id, body=cmd.body
            )
            await self._uow.comments.add(comment)
            await self._uow.watchers.add(card.id, [cmd.user_id])
            await history.record(
                self._uow,
                card,
                board,
                cmd.user_id,
                ActivityKind.COMMENTED,
                addressed=await self._mentioned(board, cmd.body),
                excerpt=cmd.body,
                comment_id=str(comment.id),
            )
            await self._uow.commit()
        return CommentResultDTO.from_entity(comment)

    async def _mentioned(
        self, board: Board, body: str
    ) -> dict[UserID, NotificationKind]:
        usernames = set(_MENTION.findall(body))
        if not usernames:
            return {}
        people = await access.list_people(self._uow, board)
        async with self._users_uow:
            users = await self._users_uow.users.list_by_ids(people)
        return {
            user.id: NotificationKind.MENTIONED
            for user in users
            if user.username in usernames
        }
