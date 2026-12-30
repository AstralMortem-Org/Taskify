from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from shared.infrastructure.db.repository import BaseSARepository
from users.domain.ids import UserID
from users.domain.value_objects import Email
from workspaces.application.exceptions import WorkspaceNotEmpty
from workspaces.application.ports.roles import IWorkspaceRoles
from workspaces.domain.entities import Invitation, Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import InvitationID, WorkspaceID
from workspaces.domain.repository import IInvitationRepository, IWorkspaceRepository
from workspaces.infrastructure.orm import (
    InvitationORM,
    WorkspaceMemberORM,
    WorkspaceORM,
)


class SAWorkspaceRepository(
    BaseSARepository[Workspace, WorkspaceORM, WorkspaceID], IWorkspaceRepository
):
    orm_model = WorkspaceORM

    def map_to_entity(self, model: WorkspaceORM) -> Workspace:
        return Workspace(
            id=WorkspaceID(model.id),
            name=model.name,
            workday_minutes=model.workday_minutes,
            members_see_time=model.members_see_time,
            roles={
                UserID(member.user_id): WorkspaceRole(member.role)
                for member in model.members
            },
        )

    def map_to_model(self, entity: Workspace) -> WorkspaceORM:
        model = WorkspaceORM(id=entity.id.value, members=[])
        self.update_model(model, entity)
        return model

    def update_model(self, model: WorkspaceORM, entity: Workspace) -> None:
        model.name = entity.name
        model.workday_minutes = entity.workday_minutes
        model.members_see_time = entity.members_see_time
        existing = {member.user_id: member for member in model.members}
        members = []
        for user_id, role in entity.roles.items():
            member = existing.get(user_id.value) or WorkspaceMemberORM(
                user_id=user_id.value
            )
            member.role = role
            members.append(member)
        model.members = members

    async def get_locked(self, id: WorkspaceID) -> Workspace | None:
        model = await self._session.scalar(
            select(WorkspaceORM).where(WorkspaceORM.id == id.value).with_for_update()
        )
        return self.map_to_entity(model) if model is not None else None

    async def list_for_user(self, user_id: UserID) -> list[Workspace]:
        rows = await self._session.scalars(
            select(WorkspaceORM)
            .where(
                WorkspaceORM.members.any(WorkspaceMemberORM.user_id == user_id.value)
            )
            .order_by(WorkspaceORM.created_at, WorkspaceORM.id)
        )
        return [self.map_to_entity(row) for row in rows]

    async def delete(self, entity: Workspace) -> None:
        try:
            await super().delete(entity)
        except IntegrityError as exc:
            raise WorkspaceNotEmpty({"workspace_id": str(entity.id)}) from exc


class SAInvitationRepository(
    BaseSARepository[Invitation, InvitationORM, InvitationID], IInvitationRepository
):
    orm_model = InvitationORM

    def map_to_entity(self, model: InvitationORM) -> Invitation:
        return Invitation(
            id=InvitationID(model.id),
            workspace_id=WorkspaceID(model.workspace_id),
            email=Email(model.email),
            role=WorkspaceRole(model.role),
            token_hash=model.token_hash,
            expires_at=model.expires_at,
            accepted_at=model.accepted_at,
        )

    def map_to_model(self, entity: Invitation) -> InvitationORM:
        model = InvitationORM(
            id=entity.id.value,
            workspace_id=entity.workspace_id.value,
            email=entity.email.value,
            role=entity.role,
            token_hash=entity.token_hash,
            expires_at=entity.expires_at,
        )
        self.update_model(model, entity)
        return model

    def update_model(self, model: InvitationORM, entity: Invitation) -> None:
        model.accepted_at = entity.accepted_at

    async def get_by_token_hash_locked(self, token_hash: str) -> Invitation | None:
        model = await self._session.scalar(
            select(InvitationORM)
            .where(InvitationORM.token_hash == token_hash)
            .with_for_update()
        )
        return self.map_to_entity(model) if model is not None else None

    async def list_open(self, workspace_id: WorkspaceID) -> list[Invitation]:
        rows = await self._session.scalars(
            select(InvitationORM)
            .where(
                InvitationORM.workspace_id == workspace_id.value,
                InvitationORM.accepted_at.is_(None),
                InvitationORM.expires_at > func.now(),
            )
            .order_by(InvitationORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def delete_open_for(self, workspace_id: WorkspaceID, email: Email) -> None:
        await self._session.execute(
            delete(InvitationORM).where(
                InvitationORM.workspace_id == workspace_id.value,
                InvitationORM.email == email.value,
                InvitationORM.accepted_at.is_(None),
            )
        )


class SAWorkspaceRoles(IWorkspaceRoles):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(
        self, workspace_id: WorkspaceID, user_id: UserID
    ) -> WorkspaceRole | None:
        return (await self.list_members(workspace_id)).get(user_id)

    async def list_members(
        self, workspace_id: WorkspaceID
    ) -> dict[UserID, WorkspaceRole]:
        rows = await self._session.execute(
            select(WorkspaceMemberORM.user_id, WorkspaceMemberORM.role).where(
                WorkspaceMemberORM.workspace_id == workspace_id.value
            )
        )
        return {UserID(user_id): WorkspaceRole(role) for user_id, role in rows}

    async def list_for_user(self, user_id: UserID) -> dict[WorkspaceID, WorkspaceRole]:
        rows = await self._session.execute(
            select(WorkspaceMemberORM.workspace_id, WorkspaceMemberORM.role).where(
                WorkspaceMemberORM.user_id == user_id.value
            )
        )
        return {WorkspaceID(id): WorkspaceRole(role) for id, role in rows}
