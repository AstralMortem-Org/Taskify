from typing import Protocol

from users.domain.value_objects import OAuthIdentity


class IOAuthClient(Protocol):
    async def get_authorization_url(self, state: str) -> str: ...
    async def fetch_identity(self, code: str) -> OAuthIdentity:
        """Raises OAuthFailed when the provider rejects the code or has no
        verified email for the account."""
        ...
