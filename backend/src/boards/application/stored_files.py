import asyncio
from collections.abc import Iterable

from boards.domain.entities import Attachment
from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey


async def delete_files(
    storage: IStorage | None, attachments: Iterable[Attachment]
) -> None:
    await delete_keys(storage, [item.storage_key for item in attachments])


async def delete_keys(storage: IStorage | None, keys: Iterable[str]) -> None:
    """Call after the commit. A file that fails to go is unreachable, not harmful."""
    if storage is None:
        return
    await asyncio.gather(
        *(storage.delete(MediaKey(key)) for key in keys),
        return_exceptions=True,
    )
