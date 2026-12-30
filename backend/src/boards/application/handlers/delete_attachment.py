from boards.application import access
from boards.application.commands import DeleteAttachmentCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.stored_files import delete_files
from boards.domain.entities import Activity
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage


class DeleteAttachmentCommandHandler(CommandHandler[DeleteAttachmentCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage | None):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: DeleteAttachmentCommand) -> None:
        async with self._uow:
            attachment, card, board = await access.get_attachment(
                self._uow, cmd.attachment_id, cmd.user_id
            )
            if attachment.uploaded_by_id != cmd.user_id:
                await access.require_manager(self._uow, board, cmd.user_id)
            await self._uow.attachments.delete(attachment)
            await self._uow.activities.add(
                Activity.record(
                    card,
                    cmd.user_id,
                    ActivityKind.DETACHED,
                    filename=attachment.filename,
                )
            )
            await self._uow.commit()
        await delete_files(self._storage, [attachment])
