import asyncio
from collections.abc import Iterable

from boards.domain.entities import Attachment
from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey


async def delete_files(
    storage: IStorage | None, attachments: Iterable[Attachment]
) -> None:
    """Call after the commit. A file that fails to go is unreachable, not harmful."""
    if storage is None:
        return
    await asyncio.gather(
        *(storage.delete(MediaKey(item.storage_key)) for item in attachments),
        return_exceptions=True,
    )
