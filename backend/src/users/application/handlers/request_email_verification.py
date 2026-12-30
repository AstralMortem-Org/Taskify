from shared.application.handlers import CommandHandler
from shared.application.ports.email import IEmailSender
from users.application.commands import RequestEmailVerificationCommand
from users.application.exceptions import UserNotFound
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork


class RequestEmailVerificationCommandHandler(
    CommandHandler[RequestEmailVerificationCommand, None]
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

    async def handle(self, cmd: RequestEmailVerificationCommand) -> None:
        async with self._uow:
            user = await self._uow.users.get(cmd.user_id)
        if user is None:
            raise UserNotFound({"user_id": str(cmd.user_id)})
        if user.email_verified:
            return
        token = self._tokens.create_email_verification_token(user.id, user.email)
        await self._email.send(
            to=user.email.value,
            subject="Confirm your email address",
            body=(
                "Confirm that this is your address: "
                f"{self._frontend_url}/auth/verify-email?token={token}\n\n"
                "If you have no Taskify account, ignore this email."
            ),
        )
