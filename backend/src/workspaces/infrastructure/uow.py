from typing import Self

from shared.infrastructure.db.uow import SAUnitOfWork
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.infrastructure.repository import (
    SAInvitationRepository,
    SAWorkspaceRepository,
)


class SAWorkspaceUnitOfWork(SAUnitOfWork, IWorkspaceUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        # New ones per transaction, as each holds on to the session.
        self._workspaces = SAWorkspaceRepository(self.session)
        self._invitations = SAInvitationRepository(self.session)
        return self

    @property
    def workspaces(self) -> SAWorkspaceRepository:
        return self._workspaces

    @property
    def invitations(self) -> SAInvitationRepository:
        return self._invitations
