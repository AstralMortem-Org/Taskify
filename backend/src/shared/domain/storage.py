from dataclasses import dataclass
from pathlib import PurePosixPath

from shared.domain.value_objects import DefaultVO

# Images people may upload, and what their files are called.
IMAGE_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
}


@dataclass(slots=True, frozen=True)
class MediaKey(DefaultVO[str]):
    def validate(self):
        if "//" in self.value:
            raise ValueError({"key": self.value})

    @property
    def path(self) -> PurePosixPath:
        return PurePosixPath(self.value)

    @property
    def filename(self) -> str:
        return self.path.name

    @property
    def extension(self) -> str:
        return self.path.suffix

    @property
    def parent(self) -> str:
        parent = str(self.path.parent)
        return "" if parent == "." else parent

    def join(self, *parts) -> MediaKey:
        return MediaKey(str(self.path.joinpath(*parts)))


@dataclass(slots=True, frozen=True)
class UploadFileForm:
    url: str
    fields: dict[str, str]
