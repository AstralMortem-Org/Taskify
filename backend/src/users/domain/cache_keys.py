import hashlib

from users.domain.ids import UserID

_REFRESH_DENYLIST_PREFIX = "auth:revoked-refresh:"
_USER_TOKENS_REVOKED_BEFORE_PREFIX = "auth:tokens-revoked-before:"


def refresh_denylist_key(refresh_token: str) -> str:
    digest = hashlib.sha256(refresh_token.encode()).hexdigest()
    return f"{_REFRESH_DENYLIST_PREFIX}{digest}"


def user_tokens_revoked_before_key(user_id: UserID) -> str:
    return f"{_USER_TOKENS_REVOKED_BEFORE_PREFIX}{user_id.value}"
