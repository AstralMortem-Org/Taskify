import uuid

from boards.application import access
from boards.application.commands import SetBackgroundImageCommand, UploadedImage
from boards.application.exceptions import UnsupportedBackground
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.application.stored_files import delete_keys
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage
from shared.domain.storage import IMAGE_EXTENSIONS, MediaKey

MAX_BACKGROUND_BYTES = 5 * 1024 * 1024
BACKGROUNDS = MediaKey("backgrounds")


class SetBackgroundImageCommandHandler(
    CommandHandler[SetBackgroundImageCommand, BoardResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: SetBackgroundImageCommand) -> BoardResultDTO:
        key = _new_key(cmd.image) if cmd.image else None
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            previous = board.background_image
            if key and cmd.image:
                await self._storage.upload(key, cmd.image.data, cmd.image.content_type)
            try:
                board.background_image = key.value if key else None
                await self._uow.boards.update(board)
                await self._uow.commit()
            except Exception:
                if key:
                    await delete_keys(self._storage, [key.value])
                raise
        if previous:
            await delete_keys(self._storage, [previous])
        return BoardResultDTO.from_entity(board)


def _new_key(image: UploadedImage) -> MediaKey:
    extension = IMAGE_EXTENSIONS.get(image.content_type)
    if extension is None:
        raise UnsupportedBackground({"allowed_types": sorted(IMAGE_EXTENSIONS)})
    if len(image.data) > MAX_BACKGROUND_BYTES:
        raise UnsupportedBackground({"max_bytes": MAX_BACKGROUND_BYTES})
    # The name is all it takes to see the image, so it cannot be guessed.
    return BACKGROUNDS.join(f"{uuid.uuid4().hex}.{extension}")
