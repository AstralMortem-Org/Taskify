"""Fail when env.example and Config drift apart (run from backend/: PYTHONPATH=src)."""

import re
import sys
from pathlib import Path

from pydantic_settings import BaseSettings

from shared.infrastructure.config import Config

# Read by the server, compose or images rather than Config.
NON_CONFIG = {
    "PORT", "WEB_CONCURRENCY", "FORWARDED_ALLOW_IPS", "GUNICORN_MAX_REQUESTS",
    "PROMETHEUS_MULTIPROC_DIR", "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB",
    "CENTRAL_HOST", "ALLOY_HOST",
}  # fmt: skip


def config_names() -> set[str]:
    names = set()
    for field in Config.model_fields.values():
        nested = field.annotation
        if isinstance(nested, type) and issubclass(nested, BaseSettings):
            names |= {f"{field.alias}__{f.alias}" for f in nested.model_fields.values()}
        else:
            names.add(str(field.alias))
    return names


def main(path: Path) -> int:
    # Commented-out `# NAME=` lines count as documented.
    documented = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]*)=", path.read_text(), re.MULTILINE))
    expected = config_names()
    missing = sorted(expected - documented)
    unknown = sorted(documented - expected - NON_CONFIG)
    for name in missing:
        print(f"{path}: missing {name} (a Config field)")
    for name in unknown:
        print(f"{path}: {name} is not a Config field; remove it or add to NON_CONFIG")
    return 1 if missing or unknown else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "env.example")))
