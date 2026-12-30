import uuid
from typing import Annotated

from fastapi import APIRouter, Query, UploadFile, status
from fastapi.responses import RedirectResponse

from users.application.commands import (
    RequestEmailVerificationCommand,
    UnlinkOAuthCommand,
    UploadAvatarCommand,
)
from users.application.handlers.upload_avatar import MAX_AVATAR_BYTES
from users.application.queries import (
    GetAvatarUrlQuery,
    GetCurrentUserQuery,
    GetOAuthUrlQuery,
    SearchUsersQuery,
)
from users.domain.enums import OAuthProvider
from users.domain.ids import OAuthAccountID, UserID
from users.presentation import providers, schemas
from users.presentation.security import UIDDep

router = APIRouter(prefix="/auth", tags=["Auth"])
users_router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/register",
    response_model=schemas.TokensResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    body: schemas.RegisterRequest, handler: providers.RegisterCommandHandlerDep
):
    result = await handler.handle(body.to_dto())
    return schemas.TokensResponse.from_dto(result)


@router.post("/login", response_model=schemas.TokensResponse)
async def login(body: schemas.LoginRequest, handler: providers.LoginCommandHandlerDep):
    result = await handler.handle(body.to_dto())
    return schemas.TokensResponse.from_dto(result)


@router.post("/refresh", response_model=schemas.TokensResponse)
async def refresh(
    body: schemas.RefreshRequest, handler: providers.RefreshTokensCommandHandlerDep
):
    result = await handler.handle(body.to_dto())
    return schemas.TokensResponse.from_dto(result)


@router.get("/me", response_model=schemas.UserResponse)
async def me(uid: UIDDep, handler: providers.GetCurrentUserQueryHandlerDep):
    result = await handler.handle(GetCurrentUserQuery(user_id=uid))
    return schemas.UserResponse.from_dto(result)


@router.patch("/me", response_model=schemas.UserResponse)
async def update_me(
    body: schemas.UpdateProfileRequest,
    uid: UIDDep,
    handler: providers.UpdateProfileCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid))
    return schemas.UserResponse.from_dto(result)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    body: schemas.ChangePasswordRequest,
    uid: UIDDep,
    handler: providers.ChangePasswordCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    body: schemas.LogoutRequest, handler: providers.LogoutCommandHandlerDep
):
    await handler.handle(body.to_dto())


@router.post("/password-reset/request", status_code=status.HTTP_204_NO_CONTENT)
async def request_password_reset(
    body: schemas.RequestPasswordResetRequest,
    handler: providers.RequestPasswordResetCommandHandlerDep,
):
    # Always 204, whether or not the email is registered (enumeration defense).
    await handler.handle(body.to_dto())


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
async def confirm_password_reset(
    body: schemas.ConfirmPasswordResetRequest,
    handler: providers.ConfirmPasswordResetCommandHandlerDep,
):
    await handler.handle(body.to_dto())


@router.post("/email-verification/request", status_code=status.HTTP_204_NO_CONTENT)
async def request_email_verification(
    uid: UIDDep, handler: providers.RequestEmailVerificationCommandHandlerDep
):
    await handler.handle(RequestEmailVerificationCommand(user_id=uid))


@router.post("/email-verification/confirm", status_code=status.HTTP_204_NO_CONTENT)
async def confirm_email(
    body: schemas.ConfirmEmailRequest, handler: providers.ConfirmEmailCommandHandlerDep
):
    await handler.handle(body.to_dto())


@router.put("/me/avatar", response_model=schemas.UserResponse)
async def upload_avatar(
    file: UploadFile, uid: UIDDep, handler: providers.UploadAvatarCommandHandlerDep
):
    result = await handler.handle(
        UploadAvatarCommand(
            user_id=uid,
            data=await file.read(MAX_AVATAR_BYTES + 1),
            content_type=file.content_type or "",
        )
    )
    return schemas.UserResponse.from_dto(result)


@router.get("/oauth/{provider}/authorize", response_model=schemas.OAuthUrlResponse)
async def oauth_authorize(
    provider: OAuthProvider, handler: providers.GetOAuthUrlQueryHandlerDep
):
    result = await handler.handle(GetOAuthUrlQuery(provider=provider))
    return schemas.OAuthUrlResponse.from_dto(result)


@router.post("/oauth/{provider}/callback", response_model=schemas.TokensResponse)
async def oauth_callback(
    provider: OAuthProvider,
    body: schemas.OAuthCallbackRequest,
    handler: providers.CompleteOAuthCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(provider))
    return schemas.TokensResponse.from_dto(result)


@router.delete("/oauth/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_oauth(
    account_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.UnlinkOAuthCommandHandlerDep,
):
    await handler.handle(
        UnlinkOAuthCommand(user_id=uid, account_id=OAuthAccountID(account_id))
    )


@users_router.get("", response_model=list[schemas.UserSummaryResponse])
async def search_users(
    uid: UIDDep,
    handler: providers.SearchUsersQueryHandlerDep,
    search: Annotated[str, Query(min_length=2, max_length=255)],
):
    result = await handler.handle(SearchUsersQuery(user_id=uid, text=search))
    return [schemas.UserSummaryResponse.from_dto(user) for user in result]


# No auth: <img> cannot send a bearer token. Ids are random UUIDs.
@users_router.get("/{user_id}/avatar", response_class=RedirectResponse)
async def get_avatar(
    user_id: uuid.UUID, handler: providers.GetAvatarUrlQueryHandlerDep
):
    url = await handler.handle(GetAvatarUrlQuery(user_id=UserID(user_id)))
    return RedirectResponse(url, headers={"Cache-Control": "private, max-age=300"})
