from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shared.presentation.http.wiring import ConfigDep, ContainerDep, EmailSenderDep
from users.presentation.providers import UOWDep as UsersUOWDep
from workspaces.application.handlers.accept_invitation import (
    AcceptInvitationCommandHandler,
)
from workspaces.application.handlers.create_workspace import (
    CreateWorkspaceCommandHandler,
)
from workspaces.application.handlers.delete_workspace import (
    DeleteWorkspaceCommandHandler,
)
from workspaces.application.handlers.get_workspace import GetWorkspaceQueryHandler
from workspaces.application.handlers.invite import InviteCommandHandler
from workspaces.application.handlers.list_workspaces import ListWorkspacesQueryHandler
from workspaces.application.handlers.remove_workspace_member import (
    RemoveWorkspaceMemberCommandHandler,
)
from workspaces.application.handlers.rename_workspace import (
    RenameWorkspaceCommandHandler,
)
from workspaces.application.handlers.revoke_invitation import (
    RevokeInvitationCommandHandler,
)
from workspaces.application.handlers.set_time_rules import SetTimeRulesCommandHandler
from workspaces.application.handlers.set_workspace_member import (
    SetWorkspaceMemberCommandHandler,
)
from workspaces.application.ports.roles import IWorkspaceRoles
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.infrastructure.repository import SAWorkspaceRoles
from workspaces.infrastructure.uow import SAWorkspaceUnitOfWork

# ============ ADAPTERS ======================================

# For units of work of other modules: reads roles inside their transaction.
workspace_roles: Callable[[AsyncSession], IWorkspaceRoles] = SAWorkspaceRoles


async def get_uow(container: ContainerDep):
    return SAWorkspaceUnitOfWork(container.session_maker)


UOWDep = Annotated[IWorkspaceUnitOfWork, Depends(get_uow)]

# ============ HANDLERS ======================================


async def create_workspace_command_handler(uow: UOWDep):
    return CreateWorkspaceCommandHandler(uow)


CreateWorkspaceCommandHandlerDep = Annotated[
    CreateWorkspaceCommandHandler, Depends(create_workspace_command_handler)
]


async def rename_workspace_command_handler(uow: UOWDep):
    return RenameWorkspaceCommandHandler(uow)


RenameWorkspaceCommandHandlerDep = Annotated[
    RenameWorkspaceCommandHandler, Depends(rename_workspace_command_handler)
]


async def delete_workspace_command_handler(uow: UOWDep):
    return DeleteWorkspaceCommandHandler(uow)


DeleteWorkspaceCommandHandlerDep = Annotated[
    DeleteWorkspaceCommandHandler, Depends(delete_workspace_command_handler)
]


async def set_workspace_member_command_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return SetWorkspaceMemberCommandHandler(uow, users_uow)


SetWorkspaceMemberCommandHandlerDep = Annotated[
    SetWorkspaceMemberCommandHandler, Depends(set_workspace_member_command_handler)
]


async def remove_workspace_member_command_handler(uow: UOWDep):
    return RemoveWorkspaceMemberCommandHandler(uow)


RemoveWorkspaceMemberCommandHandlerDep = Annotated[
    RemoveWorkspaceMemberCommandHandler,
    Depends(remove_workspace_member_command_handler),
]


async def invite_command_handler(
    uow: UOWDep, email_sender: EmailSenderDep, config: ConfigDep
):
    return InviteCommandHandler(uow, email_sender, config.app.frontend_url)


InviteCommandHandlerDep = Annotated[
    InviteCommandHandler, Depends(invite_command_handler)
]


async def revoke_invitation_command_handler(uow: UOWDep):
    return RevokeInvitationCommandHandler(uow)


RevokeInvitationCommandHandlerDep = Annotated[
    RevokeInvitationCommandHandler, Depends(revoke_invitation_command_handler)
]


async def accept_invitation_command_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return AcceptInvitationCommandHandler(uow, users_uow)


AcceptInvitationCommandHandlerDep = Annotated[
    AcceptInvitationCommandHandler, Depends(accept_invitation_command_handler)
]


async def list_workspaces_query_handler(uow: UOWDep):
    return ListWorkspacesQueryHandler(uow)


ListWorkspacesQueryHandlerDep = Annotated[
    ListWorkspacesQueryHandler, Depends(list_workspaces_query_handler)
]


async def get_workspace_query_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return GetWorkspaceQueryHandler(uow, users_uow)


GetWorkspaceQueryHandlerDep = Annotated[
    GetWorkspaceQueryHandler, Depends(get_workspace_query_handler)
]


async def set_time_rules_command_handler(uow: UOWDep):
    return SetTimeRulesCommandHandler(uow)


SetTimeRulesCommandHandlerDep = Annotated[
    SetTimeRulesCommandHandler, Depends(set_time_rules_command_handler)
]
