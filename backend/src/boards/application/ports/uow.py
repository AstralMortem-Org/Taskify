from typing import Protocol

from boards.domain.repository import (
    IActivityRepository,
    IAttachmentRepository,
    IAutomationRepository,
    IBoardRepository,
    ICardRepository,
    IChecklistRepository,
    ICommentRepository,
    IDevLinkRepository,
    IGitHubConnectionRepository,
    ILabelRepository,
    ILinkRepository,
    IListRepository,
    ISprintRepository,
    ITimerRepository,
    IViewRepository,
    IWatcherRepository,
    IWebhookRepository,
    IWorklogRepository,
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
    def worklogs(self) -> IWorklogRepository: ...
    @property
    def timers(self) -> ITimerRepository: ...
    @property
    def attachments(self) -> IAttachmentRepository: ...
    @property
    def activities(self) -> IActivityRepository: ...
    @property
    def sprints(self) -> ISprintRepository: ...
    @property
    def links(self) -> ILinkRepository: ...
    @property
    def dev_links(self) -> IDevLinkRepository: ...
    @property
    def github(self) -> IGitHubConnectionRepository: ...
    @property
    def automations(self) -> IAutomationRepository: ...
    @property
    def webhooks(self) -> IWebhookRepository: ...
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
