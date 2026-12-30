from typing import Protocol

from shared.application.ports.uow import IUnitOfWork
from workspaces.domain.repository import IInvitationRepository, IWorkspaceRepository


class IWorkspaceUnitOfWork(IUnitOfWork, Protocol):
    @property
    def workspaces(self) -> IWorkspaceRepository: ...
    @property
    def invitations(self) -> IInvitationRepository: ...
