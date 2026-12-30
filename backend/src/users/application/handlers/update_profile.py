from shared.application.handlers import CommandHandler
from users.application.commands import UpdateProfileCommand
from users.application.exceptions import UserAlreadyExists, UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserResultDTO
from users.domain.entities import User
from users.domain.ids import UserID


class UpdateProfileCommandHandler(CommandHandler[UpdateProfileCommand, UserResultDTO]):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdateProfileCommand) -> UserResultDTO:
        async with self._uow:
            user = await self._get_user(cmd.user_id)
            await self._check_not_taken(cmd)
            user.update_profile(
                email=cmd.email,
                username=cmd.username,
                full_name=cmd.full_name,
                email_notifications=cmd.email_notifications,
                mcp_enabled=cmd.mcp_enabled,
            )
            await self._uow.users.update(user)
            await self._uow.commit()
            return UserResultDTO.from_entity(user)

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None:
            raise UserNotFound({"user_id": str(uid.value)})
        return user

    async def _check_not_taken(self, cmd: UpdateProfileCommand) -> None:
        if cmd.email is not None:
            other = await self._uow.users.get_by_email(cmd.email)
            if other is not None and other.id != cmd.user_id:
                raise UserAlreadyExists({"email": cmd.email.value})
        if cmd.username is not None:
            other = await self._uow.users.get_by_username(cmd.username)
            if other is not None and other.id != cmd.user_id:
                raise UserAlreadyExists({"username": cmd.username})
