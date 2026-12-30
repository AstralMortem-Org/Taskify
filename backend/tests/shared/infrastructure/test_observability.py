import gc
import io
import json
import logging

import pytest
import structlog
from celery.signals import task_postrun

from shared.infrastructure.config import ObservabilityConfig
from shared.infrastructure.observability.logging import configure_logging
from shared.infrastructure.observability.metrics import (
    CELERY_TASK_TOTAL,
    register_celery_metrics,
)


class _Task:
    name = "tests.probe"


def test_celery_task_metrics_survive_garbage_collection():
    register_celery_metrics()
    gc.collect()
    counter = CELERY_TASK_TOTAL.labels(task=_Task.name, state="SUCCESS")
    before = counter._value.get()

    task_postrun.send(sender=None, task_id="t1", task=_Task(), state="SUCCESS")

    assert counter._value.get() == before + 1


@pytest.fixture
def json_log():
    configure_logging(ObservabilityConfig(LOG_CONSOLE=False))
    stream = io.StringIO()
    handler = logging.getLogger().handlers[0]
    assert isinstance(handler, logging.StreamHandler)
    handler.setStream(stream)

    def last_line() -> dict:
        return json.loads(stream.getvalue().strip().splitlines()[-1])

    yield last_line
    logging.getLogger().handlers = []


def test_json_log_follows_the_stack_key_contract(json_log):
    logging.getLogger("probe").warning("hello")

    line = json_log()
    assert line["message"] == "hello"
    assert line["logger"] == "probe"
    assert line["level"] == "warning"
    assert line["trace_id"] == "" and line["span_id"] == ""
    assert "timestamp" in line


def test_sensitive_keys_are_masked(json_log):
    structlog.get_logger("probe").warning("login", password="hunter2", user="bob")

    line = json_log()
    assert line["password"] == "***"
    assert line["user"] == "bob"


def test_exceptions_are_rendered(json_log):
    try:
        raise ValueError("boom")
    except ValueError:
        logging.getLogger("probe").exception("failed")

    assert "ValueError: boom" in json_log()["exception"]
