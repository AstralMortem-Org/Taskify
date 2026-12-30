"""Composition root: the only place that knows every module."""

from boards.presentation.endpoints import boards_router, cards_router, lists_router
from boards.presentation.errors import ERROR_STATUS as BOARDS_ERROR_STATUS
from files.presentation.endpoints import router as files_router
from health.presentation.endpoints import router as health_router
from shared.presentation.http.app import create_app
from users.presentation.endpoints import router as auth_router
from users.presentation.endpoints import users_router
from users.presentation.errors import ERROR_STATUS as USERS_ERROR_STATUS

app = create_app(
    api_routers=[
        auth_router,
        users_router,
        boards_router,
        lists_router,
        cards_router,
        files_router,
    ],
    root_routers=[health_router],
    error_statuses=[USERS_ERROR_STATUS, BOARDS_ERROR_STATUS],
)
