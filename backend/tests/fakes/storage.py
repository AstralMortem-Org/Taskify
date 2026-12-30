"""In-memory :class:`IStorage`. Deterministic URLs; keeps an uploaded-bytes map."""

from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey, UploadFileForm


class FakeStorage(IStorage):
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def create_upload_form(
        self, key: MediaKey, *, content_type: str | None = None
    ) -> UploadFileForm:
        return UploadFileForm(
            url=f"https://fake-storage.local/{key.value}",
            fields={"key": key.value},
        )

    async def create_download_url(
        self, key: MediaKey, *, filename: str | None = None
    ) -> str:
        return f"https://fake-storage.local/{key.value}"

    async def upload(self, key: MediaKey, data: bytes, content_type: str) -> None:
        self.objects[key.value] = data

    async def delete(self, key: MediaKey) -> None:
        self.objects.pop(key.value, None)

    async def download(self, key: MediaKey) -> bytes:
        return self.objects.get(key.value, b"")
