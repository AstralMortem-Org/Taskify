import uuid
from datetime import datetime
from typing import Annotated

from pydantic import EmailStr, Field, StringConstraints

from shared.presentation.http.schemas import Schema
from users.domain.ids import UserID
from users.domain.value_objects import Email
from users.presentation.schemas import UserSummaryResponse
from workspaces.application.commands import (
    AcceptInvitationCommand,
    CreateWorkspaceCommand,
    InviteCommand,
    RenameWorkspaceCommand,
    SetTimeRulesCommand,
    SetWorkspaceMemberCommand,
)
from workspaces.application.queries import (
    InvitationResultDTO,
    WorkspaceDetailResultDTO,
    WorkspaceMemberResultDTO,
    WorkspaceResultDTO,
)
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]


class WorkspaceRequest(Schema):
    name: Name

    def to_create_dto(self, user_id: UserID) -> CreateWorkspaceCommand:
        return CreateWorkspaceCommand(user_id=user_id, name=self.name)

    def to_rename_dto(
        self, user_id: UserID, workspace_id: uuid.UUID
    ) -> RenameWorkspaceCommand:
        return RenameWorkspaceCommand(
            user_id=user_id, workspace_id=WorkspaceID(workspace_id), name=self.name
        )


class TimeRulesRequest(Schema):
    workday_minutes: int = Field(ge=1, le=24 * 60)
    members_see_time: bool

    def to_dto(self, user_id: UserID, workspace_id: uuid.UUID) -> SetTimeRulesCommand:
        return SetTimeRulesCommand(
            user_id=user_id,
            workspace_id=WorkspaceID(workspace_id),
            workday_minutes=self.workday_minutes,
            members_see_time=self.members_see_time,
        )


class WorkspaceMemberRequest(Schema):
    role: WorkspaceRole

    def to_dto(
        self, user_id: UserID, workspace_id: uuid.UUID, member_id: uuid.UUID
    ) -> SetWorkspaceMemberCommand:
        return SetWorkspaceMemberCommand(
            user_id=user_id,
            workspace_id=WorkspaceID(workspace_id),
            member_id=UserID(member_id),
            role=self.role,
        )


class InvitationRequest(Schema):
    email: EmailStr
    role: WorkspaceRole = WorkspaceRole.MEMBER

    def to_dto(self, user_id: UserID, workspace_id: uuid.UUID) -> InviteCommand:
        return InviteCommand(
            user_id=user_id,
            workspace_id=WorkspaceID(workspace_id),
            email=Email(self.email),
            role=self.role,
        )


class AcceptInvitationRequest(Schema):
    token: str

    def to_dto(self, user_id: UserID) -> AcceptInvitationCommand:
        return AcceptInvitationCommand(user_id=user_id, token=self.token)


class WorkspaceResponse(Schema):
    id: uuid.UUID
    name: str
    role: WorkspaceRole
    workday_minutes: int
    members_see_time: bool

    @classmethod
    def from_dto(cls, dto: WorkspaceResultDTO) -> WorkspaceResponse:
        return cls(
            id=dto.id.value,
            name=dto.name,
            role=dto.role,
            workday_minutes=dto.workday_minutes,
            members_see_time=dto.members_see_time,
        )


class WorkspaceMemberResponse(UserSummaryResponse):
    role: WorkspaceRole

    @classmethod
    def from_member(cls, dto: WorkspaceMemberResultDTO) -> WorkspaceMemberResponse:
        person = UserSummaryResponse.from_dto(dto.person)
        return cls(**person.model_dump(), role=dto.role)


class InvitationResponse(Schema):
    id: uuid.UUID
    email: str
    role: WorkspaceRole
    expires_at: datetime

    @classmethod
    def from_dto(cls, dto: InvitationResultDTO) -> InvitationResponse:
        return cls(
            id=dto.id.value, email=dto.email, role=dto.role, expires_at=dto.expires_at
        )


class WorkspaceDetailResponse(WorkspaceResponse):
    members: list[WorkspaceMemberResponse]
    invitations: list[InvitationResponse]

    @classmethod
    def from_detail(cls, dto: WorkspaceDetailResultDTO) -> WorkspaceDetailResponse:
        return cls(
            **WorkspaceResponse.from_dto(dto.workspace).model_dump(),
            members=[WorkspaceMemberResponse.from_member(m) for m in dto.members],
            invitations=[InvitationResponse.from_dto(i) for i in dto.invitations],
        )
