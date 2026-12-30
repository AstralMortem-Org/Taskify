"""Prometheus metrics.

The FastAPI app exposes request metrics on ``/metrics``. Celery workers have no
HTTP surface, so they publish task metrics on a standalone metrics server
(``METRICS_PORT``) collected via Celery signals.
"""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

from prometheus_client import (
    REGISTRY,
    CollectorRegistry,
    Counter,
    Histogram,
    multiprocess,
    start_http_server,
)

from shared.infrastructure.config import ObservabilityConfig

if TYPE_CHECKING:
    from fastapi import FastAPI

CELERY_TASK_TOTAL = Counter(
    "celery_task_total",
    "Total number of Celery tasks processed.",
    ["task", "state"],
)
CELERY_TASK_DURATION = Histogram(
    "celery_task_duration_seconds",
    "Celery task execution time in seconds.",
    ["task"],
)

_task_started_at: dict[str, float] = {}
_metrics_server_started = False


def instrument_fastapi(app: FastAPI, config: ObservabilityConfig) -> None:
    if not config.metrics_enabled:
        return
    from prometheus_fastapi_instrumentator import Instrumentator

    Instrumentator(
        should_group_status_codes=True,
        excluded_handlers=["/metrics", "/health", "/api/v1/events"],
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)


def start_metrics_server(config: ObservabilityConfig) -> None:
    """Start a standalone Prometheus endpoint (used by Celery workers)."""
    global _metrics_server_started
    if not config.metrics_enabled or _metrics_server_started:
        return
    registry = REGISTRY
    # Prefork children count tasks; with a multiprocess dir the parent serves
    # their aggregate instead of its own (empty) counters.
    if metrics_dir := os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        shutil.rmtree(metrics_dir, ignore_errors=True)
        Path(metrics_dir).mkdir(parents=True, exist_ok=True)
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
    start_http_server(config.metrics_port, registry=registry)
    _metrics_server_started = True


def mark_process_dead() -> None:
    """Drop a dead prefork child's live gauges from the aggregate."""
    if os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        multiprocess.mark_process_dead(os.getpid())


def register_celery_metrics() -> None:
    from celery.signals import task_failure, task_postrun, task_prerun, task_retry

    @task_prerun.connect(weak=False)
    def _on_prerun(task_id: str | None = None, **_: Any) -> None:
        if task_id:
            _task_started_at[task_id] = time.perf_counter()

    @task_postrun.connect(weak=False)
    def _on_postrun(
        task_id: str | None = None,
        task: Any = None,
        state: str | None = None,
        **_: Any,
    ) -> None:
        name = getattr(task, "name", "unknown")
        CELERY_TASK_TOTAL.labels(task=name, state=state or "unknown").inc()
        started = _task_started_at.pop(task_id, None) if task_id else None
        if started is not None:
            CELERY_TASK_DURATION.labels(task=name).observe(
                time.perf_counter() - started
            )

    @task_failure.connect(weak=False)
    def _on_failure(sender: Any = None, **_: Any) -> None:
        name = getattr(sender, "name", "unknown")
        CELERY_TASK_TOTAL.labels(task=name, state="FAILURE").inc()

    @task_retry.connect(weak=False)
    def _on_retry(sender: Any = None, **_: Any) -> None:
        name = getattr(sender, "name", "unknown")
        CELERY_TASK_TOTAL.labels(task=name, state="RETRY").inc()


__all__ = [
    "instrument_fastapi",
    "mark_process_dead",
    "register_celery_metrics",
    "start_metrics_server",
]
