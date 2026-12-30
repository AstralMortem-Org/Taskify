import hashlib
import hmac
import uuid

from boards.application.ports.secrets import ISecrets


class DerivedSecrets(ISecrets):
    """Changing ``master`` changes them all: people have to set webhooks up again."""

    def __init__(self, master: str):
        self._master = master.encode()

    def derive(self, purpose: str, id: uuid.UUID) -> str:
        text = f"boards:{purpose}:{id}".encode()
        return hmac.new(self._master, text, hashlib.sha256).hexdigest()
