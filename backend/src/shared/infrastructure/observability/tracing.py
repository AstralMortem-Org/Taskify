from __future__ import annotations

from typing import TYPE_CHECKING, Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import ParentBasedTraceIdRatio

from shared.infrastructure.config import Environment, ObservabilityConfig

if TYPE_CHECKING:
    from fastapi import FastAPI
    from sqlalchemy.engine import Engine

_configured = False


def _provider() -> TracerProvider | None:
    provider = trace.get_tracer_provider()
    return provider if isinstance(provider, TracerProvider) else None


def configure_tracing(config: ObservabilityConfig, environment: Environment) -> bool:
    """Install the global tracer provider. Returns True when tracing is active."""
    global _configured
    if _configured:
        return _provider() is not None
    _configured = True

    if not config.otlp_endpoint:
        return False

    resource = Resource.create(
        {
            "service.name": config.service_name,
            "deployment.environment": environment.value,
        }
    )
    provider = TracerProvider(
        resource=resource,
        sampler=ParentBasedTraceIdRatio(config.trace_sample_ratio),
    )
    exporter = OTLPSpanExporter(
        endpoint=config.otlp_endpoint,
        insecure=config.otlp_insecure,
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return True


def instrument_fastapi(app: FastAPI) -> None:
    if _provider() is None:
        return
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    FastAPIInstrumentor.instrument_app(
        app,
        excluded_urls="health,ready,metrics,events",
        exclude_spans=["receive", "send"],
    )


def instrument_sqlalchemy(engine: Engine) -> None:
    if _provider() is None:
        return
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

    SQLAlchemyInstrumentor().instrument(engine=engine)


def instrument_clients() -> None:
    """Instrument process-wide clients: Redis and HTTPX."""
    if _provider() is None:
        return
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor

    RedisInstrumentor().instrument()
    HTTPXClientInstrumentor().instrument()


def instrument_celery(*_: Any, **__: Any) -> None:
    if _provider() is None:
        return
    from opentelemetry.instrumentation.celery import CeleryInstrumentor

    CeleryInstrumentor().instrument()


def shutdown_tracing() -> None:
    provider = _provider()
    if provider is not None:
        provider.shutdown()


__all__ = [
    "configure_tracing",
    "instrument_celery",
    "instrument_clients",
    "instrument_fastapi",
    "instrument_sqlalchemy",
    "shutdown_tracing",
]
