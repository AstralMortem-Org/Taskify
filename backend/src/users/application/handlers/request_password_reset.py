from shared.application.handlers import CommandHandler
from shared.application.ports.email import IEmailSender
from users.application.commands import RequestPasswordResetCommand
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.value_objects import Email


class RequestPasswordResetCommandHandler(
    CommandHandler[RequestPasswordResetCommand, None]
):
    def __init__(
        self,
        uow: IUserUnitOfWork,
        tokens: ITokens,
        email_sender: IEmailSender,
        frontend_url: str,
    ):
        self._uow = uow
        self._tokens = tokens
        self._email = email_sender
        self._frontend_url = frontend_url

    async def handle(self, cmd: RequestPasswordResetCommand) -> None:
        # Never reveal whether the email is registered: the response is identical
        # whether or not a user exists (enumeration defense).
        async with self._uow:
            user = await self._find_active_user(cmd.email)
        if user is None:
            return

        token = self._tokens.create_password_reset_token(user.id, user.role)
        await self._send(user.email, token)

    async def _find_active_user(self, email: Email) -> User | None:
        user = await self._uow.users.get_by_email(email)
        if user is None or not user.is_active:
            return None
        return user

    async def _send(self, email: Email, token: str) -> None:
        await self._email.send(
            to=email.value,
            subject="Reset your password",
            body=(
                "Choose a new password: "
                f"{self._frontend_url}/auth/forgot-password/verify?token={token}\n\n"
                "If you did not ask for this, ignore this email."
            ),
        )
