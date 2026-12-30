from typing import Any

from celery import Celery
from celery.signals import (
    beat_init,
    setup_logging,
    worker_process_init,
    worker_process_shutdown,
)

from shared.domain.clock import default_tz
from shared.infrastructure.celery.runtime import create_runtime, get_runtime
from shared.infrastructure.config import get_config
from shared.infrastructure.observability import (
    setup_worker_observability,
    setup_worker_process_observability,
    start_trace_export,
    teardown_worker_process_observability,
)

setup_worker_observability(get_config())


@setup_logging.connect
def _keep_structlog(**_: Any) -> None:
    """Connected = Celery leaves the root logger (our structlog handler) alone."""


@beat_init.connect
def _beat_init(**_: Any) -> None:
    """Beat is a process of its own, also with `worker -B`."""
    start_trace_export(get_config().observability)


@worker_process_init.connect
def _container_init(**_: Any):
    setup_worker_process_observability(get_config())
    runtime = create_runtime()
    runtime.start()


@worker_process_shutdown.connect
def _container_remove(**_: Any):
    teardown_worker_process_observability()
    runtime = get_runtime()
    if runtime is not None:
        runtime.stop()


_config = get_config().celery
_key_prefix = {"global_keyprefix": get_config().cache.redis_key_prefix}

worker = Celery(
    "worker",
    broker=str(_config.broker_url),
    backend=str(_config.backend_url),
    include=[
        "shared.infrastructure.celery.tasks",
        "notifications.presentation.tasks",
        "boards.presentation.tasks",
    ],
)

worker.conf.update(
    broker_transport_options=_key_prefix,
    result_backend_transport_options=_key_prefix,
    timezone=default_tz(),
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Run by `celery beat`, or `worker -B`. Both claim their rows, so running twice at
    # once is harmless.
    beat_schedule={
        "notification emails": {"task": "notifications.send_emails", "schedule": 60},
        "webhooks": {"task": "boards.deliver_webhooks", "schedule": 10},
        "due cards": {"task": "boards.remind_due_cards", "schedule": 300},
    },
)
