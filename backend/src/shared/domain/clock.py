from datetime import UTC, datetime


def now() -> datetime:
    return datetime.now(UTC)


def default_tz() -> str:
    return str(UTC)
