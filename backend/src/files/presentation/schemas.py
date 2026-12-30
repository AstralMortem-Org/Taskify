from files.application.commands import UploadedFileResultDTO
from shared.presentation.http.schemas import Schema


class UploadedFileResponse(Schema):
    key: str
    filename: str
    url: str
    size: int

    @classmethod
    def from_dto(cls, dto: UploadedFileResultDTO) -> UploadedFileResponse:
        return cls(
            key=dto.key.value, filename=dto.key.filename, url=dto.url, size=dto.size
        )
