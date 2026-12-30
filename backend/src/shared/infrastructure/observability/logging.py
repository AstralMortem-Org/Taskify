"""structlog configuration.

Renders structured JSON to stdout, or a colourised console when
`OBSERVABILITY__LOG_CONSOLE=true`. JSON keys follow the shared stack contract:
``timestamp, level, logger, message, trace_id, span_id`` (+ bound context). Standard-library logging (uvicorn, sqlalchemy, celery, ...) is
routed through the same pipeline so every log line shares one format, and the
active OpenTelemetry trace/span ids are attached for correlation in Tempo.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import orjson
import structlog
from opentelemetry import trace
from structlog.typing import EventDict, Processor

from shared.infrastructure.config import LogLevel, ObservabilityConfig

# stdlib loggers that ship their own handlers; we want them on the shared root.
_MANAGED_LOGGERS = (
    "uvicorn",
    "uvicorn.error",
    "uvicorn.access",
    "gunicorn",
    "gunicorn.error",
    "gunicorn.access",
    "sqlalchemy",
    "celery",
    "celery.task",
    "kombu",
)


# Values of keys containing any of these are masked before rendering.
_SENSITIVE_KEYS = ("password", "secret", "token", "authorization", "cookie", "api_key")


def _add_open_telemetry_context(
    _: Any, __: str, event_dict: MutableMapping[str, Any]
) -> EventDict:
    """Attach trace_id/span_id of the active span for log-to-trace correlation.
    Always present (empty outside a span) so the JSON shape stays stable."""
    ctx = trace.get_current_span().get_span_context()
    event_dict["trace_id"] = trace.format_trace_id(ctx.trace_id) if ctx.is_valid else ""
    event_dict["span_id"] = trace.format_span_id(ctx.span_id) if ctx.is_valid else ""
    return event_dict


def _redact_sensitive(
    _: Any, __: str, event_dict: MutableMapping[str, Any]
) -> EventDict:
    for key in event_dict:
        if any(marker in key.lower() for marker in _SENSITIVE_KEYS):
            event_dict[key] = "***"
    return event_dict


def _orjson_dumps(obj: Any, **kwargs: Any) -> str:
    return orjson.dumps(obj, **kwargs).decode()


def configure_logging(config: ObservabilityConfig) -> None:
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        _add_open_telemetry_context,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        _redact_sensitive,
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            # Hand off to the stdlib formatter so structlog and stdlib records
            # are rendered by the same ProcessorFormatter below.
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[config.log_level]
        ),
        cache_logger_on_first_use=True,
    )

    renderers: list[Processor]
    if config.log_console:
        renderers = [structlog.dev.ConsoleRenderer(colors=sys.stdout.isatty())]
    else:
        renderers = [
            structlog.processors.format_exc_info,
            structlog.processors.EventRenamer("message"),
            structlog.processors.JSONRenderer(serializer=_orjson_dumps),
        ]

    formatter = structlog.stdlib.ProcessorFormatter(
        # These run only on records coming from the stdlib logging module.
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            *renderers,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(config.log_level)

    # Let managed third-party loggers propagate to the root handler instead of
    # emitting through their own handlers with a different format.
    for name in _MANAGED_LOGGERS:
        managed = logging.getLogger(name)
        managed.handlers = []
        managed.propagate = True

    # RequestIDMiddleware writes one access line per request instead.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    # SQLAlchemy engine echo is noisy; keep it at the configured level.
    logging.getLogger("sqlalchemy.engine").setLevel(
        max(logging.WARNING, logging.getLevelNamesMapping()[config.log_level])
    )


_REQUEST_ID = "request_id"


def register_celery_request_context() -> None:
    """Carry the bound request_id from the publisher into the task's logs."""
    from celery.signals import before_task_publish, task_postrun, task_prerun

    @before_task_publish.connect(weak=False)
    def _publish(headers: dict[str, Any] | None = None, **_: Any) -> None:
        request_id = structlog.contextvars.get_contextvars().get(_REQUEST_ID)
        if headers is not None and request_id:
            headers[_REQUEST_ID] = request_id

    @task_prerun.connect(weak=False)
    def _bind(task: Any = None, **_: Any) -> None:
        request_id = getattr(getattr(task, "request", None), _REQUEST_ID, None)
        structlog.contextvars.clear_contextvars()
        if request_id:
            structlog.contextvars.bind_contextvars(request_id=request_id)

    @task_postrun.connect(weak=False)
    def _clear(**_: Any) -> None:
        structlog.contextvars.clear_contextvars()


def get_logger(*args: Any, **kwargs: Any) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(*args, **kwargs)


__all__ = [
    "LogLevel",
    "configure_logging",
    "get_logger",
    "register_celery_request_context",
]
