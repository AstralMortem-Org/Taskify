from typing import Protocol

from boards.domain.repository import (
    IActivityRepository,
    IAttachmentRepository,
    IBoardRepository,
    ICardRepository,
    IChecklistRepository,
    ICommentRepository,
    ILabelRepository,
    ILinkRepository,
    IListRepository,
    ISprintRepository,
    IViewRepository,
    IWatcherRepository,
)
from notifications.application.ports.notifier import INotifier
from shared.application.ports.uow import IUnitOfWork
from workspaces.application.ports.roles import IWorkspaceRoles


class IBoardUnitOfWork(IUnitOfWork, Protocol):
    @property
    def boards(self) -> IBoardRepository: ...
    @property
    def lists(self) -> IListRepository: ...
    @property
    def cards(self) -> ICardRepository: ...
    @property
    def labels(self) -> ILabelRepository: ...
    @property
    def checklist(self) -> IChecklistRepository: ...
    @property
    def comments(self) -> ICommentRepository: ...
    @property
    def attachments(self) -> IAttachmentRepository: ...
    @property
    def activities(self) -> IActivityRepository: ...
    @property
    def sprints(self) -> ISprintRepository: ...
    @property
    def links(self) -> ILinkRepository: ...
    @property
    def views(self) -> IViewRepository: ...
    @property
    def watchers(self) -> IWatcherRepository: ...
    @property
    def notifier(self) -> INotifier: ...

    def announce(self, *topics: str) -> None:
        """Tells open browsers about these once the commit has succeeded."""
        ...

    @property
    def workspace_roles(self) -> IWorkspaceRoles: ...
