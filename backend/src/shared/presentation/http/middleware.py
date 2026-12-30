import time
import uuid

import structlog
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

REQUEST_ID_HEADER = "X-Request-ID"
_REQUEST_ID_KEY = REQUEST_ID_HEADER.lower().encode()
# Probes and scrapes would drown the access log.
_QUIET_PATHS = frozenset({"/health", "/ready", "/metrics"})

_access_log = structlog.get_logger("http.access")


class RequestIDMiddleware:
    """Correlate every request: honour an inbound X-Request-ID or mint one, bind
    it into structlog's contextvars so every log line of the request carries it,
    echo it back on the response and write one access line per request (the
    uvicorn access log is off). Pure ASGI — no BaseHTTPMiddleware task/stream
    overhead. Pairs with the OpenTelemetry trace_id: the request id is the
    human-facing handle, the trace id links to Tempo.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = (
            next(
                (v.decode() for k, v in scope["headers"] if k == _REQUEST_ID_KEY),
                None,
            )
            or uuid.uuid4().hex
        )
        structlog.contextvars.bind_contextvars(request_id=request_id)
        status_code = 500
        started = time.perf_counter()

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message).append(REQUEST_ID_HEADER, request_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            if scope["path"] not in _QUIET_PATHS:
                await _access_log.ainfo(
                    "request",
                    method=scope["method"],
                    path=scope["path"],
                    status=status_code,
                    duration_ms=round((time.perf_counter() - started) * 1000, 1),
                )
            structlog.contextvars.clear_contextvars()
