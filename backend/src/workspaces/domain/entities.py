import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from shared.domain import clock
from shared.domain.entities import IDEntity
from users.domain.ids import UserID
from users.domain.value_objects import Email
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.exceptions import LastWorkspaceAdmin
from workspaces.domain.ids import InvitationID, WorkspaceID

INVITATION_LIFETIME = timedelta(days=7)


@dataclass(slots=True, eq=False)  # keep IDEntity's id-based __eq__/__hash__
class Workspace(IDEntity[WorkspaceID]):
    name: str
    workday_minutes: int = 8 * 60
    # Admins always see it.
    members_see_time: bool = False
    roles: dict[UserID, WorkspaceRole] = field(default_factory=dict)

    @classmethod
    def create(cls, *, name: str, admin_id: UserID) -> Workspace:
        return cls(id=WorkspaceID(), name=name, roles={admin_id: WorkspaceRole.ADMIN})

    def rename(self, name: str) -> None:
        self.name = name

    def set_time_rules(self, *, workday_minutes: int, members_see_time: bool) -> None:
        self.workday_minutes = workday_minutes
        self.members_see_time = members_see_time

    def shows_time_of_others(self, user_id: UserID) -> bool:
        return self.members_see_time or self.roles[user_id] is WorkspaceRole.ADMIN

    def set_role(self, user_id: UserID, role: WorkspaceRole) -> None:
        if role is not WorkspaceRole.ADMIN:
            self._keep_an_admin_besides(user_id)
        self.roles[user_id] = role

    def remove(self, user_id: UserID) -> None:
        self._keep_an_admin_besides(user_id)
        self.roles.pop(user_id, None)

    def _keep_an_admin_besides(self, user_id: UserID) -> None:
        admins = {id for id, role in self.roles.items() if role is WorkspaceRole.ADMIN}
        if admins == {user_id}:
            raise LastWorkspaceAdmin({"workspace_id": str(self.id)})


@dataclass(slots=True, eq=False)
class Invitation(IDEntity[InvitationID]):
    workspace_id: WorkspaceID
    email: Email
    role: WorkspaceRole
    token_hash: str
    expires_at: datetime
    accepted_at: datetime | None = None

    @classmethod
    def create(
        cls, *, workspace_id: WorkspaceID, email: Email, role: WorkspaceRole
    ) -> tuple[Invitation, str]:
        """Returns the token too: only its hash is kept."""
        token = secrets.token_urlsafe(32)
        invitation = cls(
            id=InvitationID(),
            workspace_id=workspace_id,
            email=email,
            role=role,
            token_hash=cls.hash_token(token),
            expires_at=clock.now() + INVITATION_LIFETIME,
        )
        return invitation, token

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    @property
    def is_open(self) -> bool:
        return self.accepted_at is None and self.expires_at > clock.now()

    def accept(self) -> None:
        self.accepted_at = clock.now()
