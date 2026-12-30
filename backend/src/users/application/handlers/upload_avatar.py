import contextlib
import uuid

from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage
from shared.domain.storage import IMAGE_EXTENSIONS, MediaKey
from users.application.commands import UploadAvatarCommand
from users.application.exceptions import UnsupportedAvatar, UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserResultDTO
from users.domain.entities import User
from users.domain.ids import UserID

MAX_AVATAR_BYTES = 5 * 1024 * 1024


class UploadAvatarCommandHandler(CommandHandler[UploadAvatarCommand, UserResultDTO]):
    def __init__(self, uow: IUserUnitOfWork, storage: IStorage):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: UploadAvatarCommand) -> UserResultDTO:
        key = self._new_key(cmd)
        async with self._uow:
            user = await self._get_user(cmd.user_id)
            previous = user.avatar
            await self._storage.upload(key, cmd.data, cmd.content_type)
            user.change_avatar(key.value)
            await self._uow.users.update(user)
            await self._uow.commit()
        if previous is not None:
            # The new avatar is saved; a leftover old file is harmless.
            with contextlib.suppress(Exception):
                await self._storage.delete(MediaKey(previous))
        return UserResultDTO.from_entity(user)

    def _new_key(self, cmd: UploadAvatarCommand) -> MediaKey:
        extension = IMAGE_EXTENSIONS.get(cmd.content_type)
        if extension is None:
            raise UnsupportedAvatar({"allowed_types": sorted(IMAGE_EXTENSIONS)})
        if len(cmd.data) > MAX_AVATAR_BYTES:
            raise UnsupportedAvatar({"max_bytes": MAX_AVATAR_BYTES})
        # A fresh name per upload, so browsers never show a cached old picture.
        return MediaKey(f"avatars/{cmd.user_id}/{uuid.uuid4().hex}.{extension}")

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None:
            raise UserNotFound({"user_id": str(uid)})
        return user
