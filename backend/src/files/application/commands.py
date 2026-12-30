from dataclasses import dataclass

from shared.application.commands import Command, CommandResultDTO
from shared.domain.storage import MediaKey


@dataclass(slots=True, frozen=True)
class UploadFileCommand(Command):
    key: MediaKey
    data: bytes
    content_type: str


@dataclass(slots=True, frozen=True)
class UploadedFileResultDTO(CommandResultDTO):
    key: MediaKey
    url: str
    size: int
