from collections.abc import Mapping, Sequence
from enum import StrEnum

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.infrastructure.config import Environment, get_config
from shared.infrastructure.observability import setup_api_observability
from shared.presentation.http.exceptions import register_exception_handlers
from shared.presentation.http.lifespan import lifespan
from shared.presentation.http.middleware import RequestIDMiddleware


def create_app(
    *,
    api_routers: Sequence[APIRouter],
    root_routers: Sequence[APIRouter] = (),
    error_statuses: Sequence[Mapping[StrEnum, int]] = (),
) -> FastAPI:
    """Build the app from module parts. Module wiring lives in ``main.py``."""
    config = get_config()

    is_prod = config.environment is Environment.PROD
    app = FastAPI(
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )

    api = APIRouter(prefix="/api/v1")
    for router in api_routers:
        api.include_router(router)
    app.include_router(api)
    for router in root_routers:
        app.include_router(router)
    register_exception_handlers(app, *error_statuses)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors.allow_origins,
        allow_credentials=config.cors.allow_credentials,
        allow_methods=config.cors.allow_methods,
        allow_headers=config.cors.allow_headers,
    )
    # Added last so it is the outermost middleware: every log line — including
    # CORS handling and the exception handlers — runs with request_id bound.
    app.add_middleware(RequestIDMiddleware)

    setup_api_observability(app, config)

    return app
