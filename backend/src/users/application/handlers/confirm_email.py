from shared.application.handlers import CommandHandler
from users.application.commands import ConfirmEmailCommand
from users.application.exceptions import InvalidToken
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork


class ConfirmEmailCommandHandler(CommandHandler[ConfirmEmailCommand, None]):
    def __init__(self, uow: IUserUnitOfWork, tokens: ITokens):
        self._uow = uow
        self._tokens = tokens

    async def handle(self, cmd: ConfirmEmailCommand) -> None:
        user_id, email = self._tokens.read_email_verification_token(cmd.token)
        async with self._uow:
            user = await self._uow.users.get(user_id)
            if user is None or not user.verify_email(email):
                raise InvalidToken(msg="The account no longer uses this address")
            await self._uow.users.update(user)
            await self._uow.commit()
