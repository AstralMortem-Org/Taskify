import logging

import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from shared.infrastructure.config import Environment, ObservabilityConfig


def configure_sentry(config: ObservabilityConfig, environment: Environment) -> bool:
    """Initialise Sentry. Returns True when enabled."""
    if not config.sentry_dsn:
        return False

    sentry_sdk.init(
        dsn=config.sentry_dsn,
        environment=config.sentry_environment or environment.value,
        release=config.sentry_release,
        traces_sample_rate=config.sentry_traces_sample_rate,
        include_local_variables=False,  # frame locals often hold secrets
        # Explicit list below; auto-probing every installed library costs ~2-4% CPU.
        auto_enabling_integrations=False,
        integrations=[
            StarletteIntegration(),
            FastApiIntegration(),
            CeleryIntegration(),
            SqlalchemyIntegration(),
            RedisIntegration(),
            # Logs are breadcrumbs only: the framework integrations capture the
            # exceptions, so error logs don't create duplicate events.
            LoggingIntegration(level=logging.INFO, event_level=None),
        ],
    )
    return True


__all__ = ["configure_sentry"]
