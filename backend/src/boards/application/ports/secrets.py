import uuid
from typing import Protocol


class ISecrets(Protocol):
    """Secrets that can be worked out again, so none is stored."""

    def derive(self, purpose: str, id: uuid.UUID) -> str: ...
