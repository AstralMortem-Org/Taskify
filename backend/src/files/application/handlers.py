from files.application.commands import UploadedFileResultDTO, UploadFileCommand
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage


class UploadFileCommandHandler(
    CommandHandler[UploadFileCommand, UploadedFileResultDTO]
):
    def __init__(self, storage: IStorage):
        self._storage = storage

    async def handle(self, cmd: UploadFileCommand) -> UploadedFileResultDTO:
        await self._storage.upload(cmd.key, cmd.data, cmd.content_type)
        return UploadedFileResultDTO(
            key=cmd.key,
            url=await self._storage.create_download_url(cmd.key),
            size=len(cmd.data),
        )
