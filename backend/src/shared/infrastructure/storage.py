from typing import Any
from urllib.parse import quote

from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey, UploadFileForm
from shared.infrastructure.config import StorageConfig


class S3Storage(IStorage):
    def __init__(self, client: Any, config: StorageConfig):
        # The long-lived aiobotocore S3 client from the container.
        self._client = client
        self._config = config

    async def create_upload_form(
        self, key: MediaKey, *, content_type: str | None = None
    ) -> UploadFileForm:
        fields: dict[str, str] = {}
        conditions: list = []
        if content_type is not None:
            fields["Content-Type"] = content_type
            conditions.append({"Content-Type": content_type})

        resp = await self._client.generate_presigned_post(
            Bucket=self._config.bucket,
            Key=key.value,
            Fields=fields or None,
            Conditions=conditions or None,
            ExpiresIn=self._config.upload_expiry,
        )
        return UploadFileForm(url=resp["url"], fields=resp["fields"])

    async def create_download_url(
        self, key: MediaKey, *, filename: str | None = None
    ) -> str:
        params = {"Bucket": self._config.bucket, "Key": key.value}
        if filename is not None:
            params["ResponseContentDisposition"] = (
                f"attachment; filename*=UTF-8''{quote(filename, safe='')}"
            )
        return await self._client.generate_presigned_url(
            "get_object",
            Params=params,
            ExpiresIn=self._config.download_expiry,
        )

    async def upload(self, key: MediaKey, data: bytes, content_type: str) -> None:
        await self._client.put_object(
            Bucket=self._config.bucket,
            Key=key.value,
            Body=data,
            ContentType=content_type,
        )

    async def delete(self, key: MediaKey) -> None:
        await self._client.delete_object(Bucket=self._config.bucket, Key=key.value)

    async def download(self, key: MediaKey) -> bytes:
        resp = await self._client.get_object(Bucket=self._config.bucket, Key=key.value)
        async with resp["Body"] as body:
            return await body.read()
