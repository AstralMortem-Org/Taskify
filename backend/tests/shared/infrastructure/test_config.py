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


def test_what_autodeploy_injects_is_understood(monkeypatch):
    for name in ("CELERY__BROKER_URL", "CELERY__BACKEND_URL"):
        monkeypatch.delenv(name, raising=False)
    for name, value in {
        "CACHE__REDIS_URL": "redis://r_1:pw@redis:6379/0",
        "CACHE__REDIS_KEY_PREFIX": "r_1:",
        "OBSERVABILITY__TRACE_SAMPLE_RATIO": "0.1",
        "OTEL_SERVICE_NAME": "shop-api",
        "OTEL_EXPORTER_OTLP_ENDPOINT": "http://alloy:4317",
        "SENTRY_DSN": "http://key@ad-traefik/1",
        "SENTRY_RELEASE": "abc",
        "SENTRY_ENVIRONMENT": "staging",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("SERVICE_NAME", "OTLP_ENDPOINT", "SENTRY_DSN"):
        monkeypatch.delenv(f"OBSERVABILITY__{name}", raising=False)

    config = Config(_env_file=None)

    assert config.cache.redis_key_prefix == "r_1:"
    assert config.celery.broker_url == config.cache.redis_url
    assert config.celery.backend_url == config.cache.redis_url
    observability = config.observability
    assert observability.service_name == "shop-api"
    assert observability.otlp_endpoint == "http://alloy:4317"
    assert observability.sentry_dsn == "http://key@ad-traefik/1"
    assert observability.sentry_release == "abc"
    assert observability.sentry_environment == "staging"

    monkeypatch.setenv("OBSERVABILITY__SERVICE_NAME", "own")
    monkeypatch.setenv("OBSERVABILITY__SENTRY_DSN", "http://own@glitchtip/1")
    observability = Config(_env_file=None).observability
    assert observability.service_name == "own"
    assert observability.sentry_dsn == "http://own@glitchtip/1"
