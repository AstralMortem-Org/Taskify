"""Production server: gunicorn managing uvicorn workers.

gunicorn reads this file from the working directory, so `gunicorn` alone starts
the app (the image CMD). Every knob is env-driven.

No preload: each worker imports the app after fork, so DB/Redis pools, OTel
exporters, Sentry and Pyroscope are created per worker (their threads and
sockets don't survive fork).
"""

import os
import shutil
from pathlib import Path
from typing import Any

wsgi_app = "main:app"
pythonpath = "src"
bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
worker_class = "uvicorn_worker.UvicornWorker"
# Async workers: ~1 per core. Mind the DB budget:
# workers * (DATABASE__POOL_SIZE + DATABASE__MAX_OVERFLOW) < max_connections.
workers = int(os.getenv("WEB_CONCURRENCY", os.cpu_count() or 1))
timeout = 60
graceful_timeout = 30  # keep compose stop_grace_period above this
keepalive = 5
worker_tmp_dir = "/dev/shm"  # heartbeat file off the overlay filesystem
forwarded_allow_ips = os.getenv("FORWARDED_ALLOW_IPS", "127.0.0.1")
# 0 = never recycle. Set when a leak shows up; each recycle leaves a dead
# worker's metric files until the next start.
max_requests = int(os.getenv("GUNICORN_MAX_REQUESTS", "0"))
max_requests_jitter = max_requests // 10
accesslog = None  # RequestIDMiddleware logs every request once
# Runtime control socket (gunicornc) is unused; it needs a writable $HOME.
control_socket_disable = True
errorlog = "-"
loglevel = os.getenv("OBSERVABILITY__LOG_LEVEL", "info").lower()

_metrics_dir = os.getenv("PROMETHEUS_MULTIPROC_DIR")


def on_starting(server: Any) -> None:
    # Start every run with an empty multiprocess dir (stale pids skew counters).
    if _metrics_dir:
        path = Path(_metrics_dir)
        shutil.rmtree(path, ignore_errors=True)
        path.mkdir(parents=True, exist_ok=True)


def child_exit(server: Any, worker: Any) -> None:
    if _metrics_dir:
        from prometheus_client import multiprocess

        multiprocess.mark_process_dead(worker.pid)
