from shared.application.handlers import CommandHandler
from users.application.commands import ChangePasswordCommand
from users.application.exceptions import IncorrectPassword, UserNotFound
from users.application.ports.hasher import IHasher
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.ids import UserID


class ChangePasswordCommandHandler(CommandHandler[ChangePasswordCommand, None]):
    def __init__(self, uow: IUserUnitOfWork, hasher: IHasher):
        self._uow = uow
        self._hasher = hasher

    async def handle(self, cmd: ChangePasswordCommand) -> None:
        async with self._uow:
            user = await self._get_user(cmd.user_id)
            await self._verify_current_password(user, cmd.current_password)
            user.change_password(await self._hasher.hash(cmd.new_password))
            await self._uow.users.update(user)
            await self._uow.commit()

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None:
            raise UserNotFound({"user_id": str(uid.value)})
        return user

    async def _verify_current_password(self, user: User, current_password: str) -> None:
        if not await self._hasher.verify(current_password, user.password):
            raise IncorrectPassword()
