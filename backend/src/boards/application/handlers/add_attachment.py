from boards.application import access
from boards.application.commands import AddAttachmentCommand
from boards.application.exceptions import AttachmentTooLarge
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import AttachmentResultDTO
from boards.application.stored_files import delete_files
from boards.domain.entities import Activity, Attachment
from boards.domain.enums import ActivityKind
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024


class AddAttachmentCommandHandler(
    CommandHandler[AddAttachmentCommand, AttachmentResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: AddAttachmentCommand) -> AttachmentResultDTO:
        if len(cmd.data) > MAX_ATTACHMENT_BYTES:
            raise AttachmentTooLarge({"max_bytes": MAX_ATTACHMENT_BYTES})
        async with self._uow:
            card, _ = await access.get_card(self._uow, cmd.card_id, cmd.user_id)
            attachment = Attachment.create(
                card=card,
                uploaded_by_id=cmd.user_id,
                filename=cmd.filename,
                content_type=cmd.content_type,
                size=len(cmd.data),
            )
            await self._storage.upload(
                MediaKey(attachment.storage_key), cmd.data, cmd.content_type
            )
            try:
                await self._uow.attachments.add(attachment)
                await self._uow.activities.add(
                    Activity.record(
                        card,
                        cmd.user_id,
                        ActivityKind.ATTACHED,
                        filename=attachment.filename,
                    )
                )
                await self._uow.commit()
            except Exception:
                await delete_files(self._storage, [attachment])
                raise
        return AttachmentResultDTO.from_entity(attachment)
