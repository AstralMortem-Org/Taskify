"""Observability wiring: structlog logging, Prometheus metrics, OpenTelemetry
tracing (to Tempo), Sentry error tracking (GlitchTip) and Pyroscope profiling.

Two entrypoints assemble the stack for the two process types:

- ``setup_api_observability`` — called from the FastAPI app factory / lifespan.
- ``setup_worker_observability`` — called on Celery worker start.
- ``setup_worker_process_observability`` — called in each forked Celery child.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from shared.infrastructure.config import Config

from .logging import (
    configure_logging,
    get_logger,
    register_celery_request_context,
)
from .metrics import (
    instrument_fastapi as _metrics_instrument_fastapi,
)
from .metrics import (
    mark_process_dead,
    register_celery_metrics,
    start_metrics_server,
)
from .profiling import configure_profiling
from .sentry import configure_sentry
from .tracing import (
    configure_tracing,
    instrument_celery,
    instrument_clients,
    instrument_sqlalchemy,
    shutdown_tracing,
    start_trace_export,
)
from .tracing import (
    instrument_fastapi as _trace_instrument_fastapi,
)

if TYPE_CHECKING:
    from fastapi import FastAPI


def setup_api_observability(app: FastAPI, config: Config) -> None:
    """Wire logging, Sentry, tracing and metrics into the FastAPI app.

    Call this from the app factory before the app starts serving. Client and
    SQLAlchemy instrumentation happens later in the lifespan once those objects
    exist (see ``instrument_runtime``).
    """
    obs = config.observability
    configure_logging(obs)
    configure_sentry(obs, config.environment)
    configure_tracing(obs, config.environment)
    configure_profiling(obs, config.environment)
    register_celery_request_context()
    _trace_instrument_fastapi(app)
    _metrics_instrument_fastapi(app, obs)


def instrument_runtime(config: Config) -> None:
    """Instrument process-wide clients (Redis, HTTPX) once they are created."""
    del config
    instrument_clients()


def setup_worker_observability(config: Config) -> None:
    """Wire logging, Sentry, tracing and metrics into a Celery worker process."""
    obs = config.observability
    configure_logging(obs)
    configure_sentry(obs, config.environment)
    configure_tracing(obs, config.environment, export=False)
    instrument_celery()
    instrument_clients()
    register_celery_request_context()
    register_celery_metrics()
    start_metrics_server(obs)


def setup_worker_process_observability(config: Config) -> None:
    """Per-child setup for prefork Celery workers (threads don't survive fork)."""
    start_trace_export(config.observability)
    configure_profiling(config.observability, config.environment)


def teardown_worker_process_observability() -> None:
    """Per-child teardown for prefork Celery workers."""
    mark_process_dead()


__all__ = [
    "get_logger",
    "instrument_runtime",
    "instrument_sqlalchemy",
    "setup_api_observability",
    "setup_worker_observability",
    "setup_worker_process_observability",
    "shutdown_tracing",
    "start_trace_export",
    "teardown_worker_process_observability",
]
