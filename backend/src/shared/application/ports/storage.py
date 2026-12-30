from typing import Protocol

from shared.domain.storage import MediaKey, UploadFileForm


class IStorage(Protocol):
    async def create_upload_form(
        self, key: MediaKey, *, content_type: str | None = None
    ) -> UploadFileForm: ...
    async def create_download_url(
        self, key: MediaKey, *, filename: str | None = None
    ) -> str:
        """With a filename, browsers save the file instead of opening it."""
        ...

    async def upload(self, key: MediaKey, data: bytes, content_type: str) -> None: ...
    async def delete(self, key: MediaKey) -> None: ...
    async def download(self, key: MediaKey) -> bytes: ...
