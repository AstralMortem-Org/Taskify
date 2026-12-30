from fastapi import APIRouter, status

from notifications.application.queries import ListNotificationsQuery
from notifications.presentation import providers, schemas
from users.presentation.security import UIDDep

notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


@notifications_router.get("", response_model=schemas.NotificationsResponse)
async def list_notifications(
    uid: UIDDep, handler: providers.ListNotificationsQueryHandlerDep
):
    result = await handler.handle(ListNotificationsQuery(user_id=uid))
    return schemas.NotificationsResponse.from_dto(result)


@notifications_router.post("/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_read(
    body: schemas.MarkReadRequest,
    uid: UIDDep,
    handler: providers.MarkReadCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid))
