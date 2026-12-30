import uuid

from fastapi import APIRouter, status

from users.domain.ids import UserID
from users.presentation.security import UIDDep
from workspaces.application.commands import (
    DeleteWorkspaceCommand,
    RemoveWorkspaceMemberCommand,
    RevokeInvitationCommand,
)
from workspaces.application.queries import GetWorkspaceQuery, ListWorkspacesQuery
from workspaces.domain.ids import InvitationID, WorkspaceID
from workspaces.presentation import providers, schemas

workspaces_router = APIRouter(prefix="/workspaces", tags=["Workspaces"])
invitations_router = APIRouter(prefix="/invitations", tags=["Workspaces"])

workspace_routers = (workspaces_router, invitations_router)


@workspaces_router.get("", response_model=list[schemas.WorkspaceResponse])
async def list_workspaces(
    uid: UIDDep, handler: providers.ListWorkspacesQueryHandlerDep
):
    result = await handler.handle(ListWorkspacesQuery(user_id=uid))
    return [schemas.WorkspaceResponse.from_dto(item) for item in result]


@workspaces_router.post(
    "", response_model=schemas.WorkspaceResponse, status_code=status.HTTP_201_CREATED
)
async def create_workspace(
    body: schemas.WorkspaceRequest,
    uid: UIDDep,
    handler: providers.CreateWorkspaceCommandHandlerDep,
):
    result = await handler.handle(body.to_create_dto(uid))
    return schemas.WorkspaceResponse.from_dto(result)


@workspaces_router.get(
    "/{workspace_id}", response_model=schemas.WorkspaceDetailResponse
)
async def get_workspace(
    workspace_id: uuid.UUID, uid: UIDDep, handler: providers.GetWorkspaceQueryHandlerDep
):
    result = await handler.handle(
        GetWorkspaceQuery(user_id=uid, workspace_id=WorkspaceID(workspace_id))
    )
    return schemas.WorkspaceDetailResponse.from_detail(result)


@workspaces_router.put("/{workspace_id}", response_model=schemas.WorkspaceResponse)
async def rename_workspace(
    workspace_id: uuid.UUID,
    body: schemas.WorkspaceRequest,
    uid: UIDDep,
    handler: providers.RenameWorkspaceCommandHandlerDep,
):
    result = await handler.handle(body.to_rename_dto(uid, workspace_id))
    return schemas.WorkspaceResponse.from_dto(result)


@workspaces_router.put(
    "/{workspace_id}/time-rules", response_model=schemas.WorkspaceResponse
)
async def set_time_rules(
    workspace_id: uuid.UUID,
    body: schemas.TimeRulesRequest,
    uid: UIDDep,
    handler: providers.SetTimeRulesCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, workspace_id))
    return schemas.WorkspaceResponse.from_dto(result)


@workspaces_router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteWorkspaceCommandHandlerDep,
):
    await handler.handle(
        DeleteWorkspaceCommand(user_id=uid, workspace_id=WorkspaceID(workspace_id))
    )


@workspaces_router.put(
    "/{workspace_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def set_workspace_member(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    body: schemas.WorkspaceMemberRequest,
    uid: UIDDep,
    handler: providers.SetWorkspaceMemberCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, workspace_id, member_id))


@workspaces_router.delete(
    "/{workspace_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_workspace_member(
    workspace_id: uuid.UUID,
    member_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.RemoveWorkspaceMemberCommandHandlerDep,
):
    await handler.handle(
        RemoveWorkspaceMemberCommand(
            user_id=uid,
            workspace_id=WorkspaceID(workspace_id),
            member_id=UserID(member_id),
        )
    )


@workspaces_router.post(
    "/{workspace_id}/invitations",
    response_model=schemas.InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def invite(
    workspace_id: uuid.UUID,
    body: schemas.InvitationRequest,
    uid: UIDDep,
    handler: providers.InviteCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, workspace_id))
    return schemas.InvitationResponse.from_dto(result)


@invitations_router.post("/accept", response_model=schemas.WorkspaceResponse)
async def accept_invitation(
    body: schemas.AcceptInvitationRequest,
    uid: UIDDep,
    handler: providers.AcceptInvitationCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid))
    return schemas.WorkspaceResponse.from_dto(result)


@invitations_router.delete("/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.RevokeInvitationCommandHandlerDep,
):
    await handler.handle(
        RevokeInvitationCommand(user_id=uid, invitation_id=InvitationID(invitation_id))
    )
