import pytest
from pydantic import ValidationError

from shared.infrastructure.config import Config


def test_prod_refuses_a_weak_jwt_secret(monkeypatch):
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("JWT__SECRET_KEY", "change-me")

    with pytest.raises(ValidationError, match="JWT__SECRET_KEY"):
        Config(_env_file=None)


def test_prod_accepts_a_strong_jwt_secret(monkeypatch):
    monkeypatch.setenv("ENV", "prod")
    monkeypatch.setenv("JWT__SECRET_KEY", "x" * 32)

    assert Config(_env_file=None).jwt.secret_key.get_secret_value() == "x" * 32


def test_dev_allows_the_placeholder_secret(monkeypatch):
    monkeypatch.setenv("ENV", "dev")
    monkeypatch.setenv("JWT__SECRET_KEY", "change-me")

    Config(_env_file=None)
