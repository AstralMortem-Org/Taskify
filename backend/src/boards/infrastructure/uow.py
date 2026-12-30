from collections.abc import Callable
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from boards.application.ports.uow import IBoardUnitOfWork
from boards.infrastructure.repository import (
    SAActivityRepository,
    SAAttachmentRepository,
    SAAutomationRepository,
    SABoardRepository,
    SACardRepository,
    SAChecklistRepository,
    SACommentRepository,
    SADevLinkRepository,
    SAGitHubConnectionRepository,
    SALabelRepository,
    SALinkRepository,
    SAListRepository,
    SASprintRepository,
    SATimerRepository,
    SAViewRepository,
    SAWatcherRepository,
    SAWebhookRepository,
    SAWorklogRepository,
)
from notifications.application.ports.notifier import INotifier
from shared.application.ports.events import IEventPublisher
from shared.infrastructure.db.uow import SAUnitOfWork
from workspaces.application.ports.roles import IWorkspaceRoles


class SABoardUnitOfWork(SAUnitOfWork, IBoardUnitOfWork):
    def __init__(
        self,
        factory: async_sessionmaker[AsyncSession],
        workspace_roles: Callable[[AsyncSession], IWorkspaceRoles],
        notifier: Callable[[AsyncSession], INotifier],
        events: IEventPublisher,
    ):
        super().__init__(factory)
        self._roles_factory = workspace_roles
        self._notifier_factory = notifier
        self._events = events

    async def __aenter__(self) -> Self:
        await super().__aenter__()
        # New ones per transaction, as each holds on to the session.
        self._boards = SABoardRepository(self.session)
        self._lists = SAListRepository(self.session)
        self._cards = SACardRepository(self.session)
        self._labels = SALabelRepository(self.session)
        self._checklist = SAChecklistRepository(self.session)
        self._comments = SACommentRepository(self.session)
        self._worklogs = SAWorklogRepository(self.session)
        self._timers = SATimerRepository(self.session)
        self._attachments = SAAttachmentRepository(self.session)
        self._activities = SAActivityRepository(self.session)
        self._sprints = SASprintRepository(self.session)
        self._links = SALinkRepository(self.session)
        self._dev_links = SADevLinkRepository(self.session)
        self._github = SAGitHubConnectionRepository(self.session)
        self._automations = SAAutomationRepository(self.session)
        self._webhooks = SAWebhookRepository(self.session)
        self._views = SAViewRepository(self.session)
        self._watchers = SAWatcherRepository(self.session)
        self._workspace_roles = self._roles_factory(self.session)
        self._notifier = self._notifier_factory(self.session)
        self._topics: set[str] = set()
        return self

    def announce(self, *topics: str) -> None:
        self._topics.update(topics)

    async def commit(self) -> None:
        await super().commit()
        topics, self._topics = self._topics, set()
        await self._events.publish(topics)

    @property
    def sprints(self) -> SASprintRepository:
        return self._sprints

    @property
    def links(self) -> SALinkRepository:
        return self._links

    @property
    def dev_links(self) -> SADevLinkRepository:
        return self._dev_links

    @property
    def github(self) -> SAGitHubConnectionRepository:
        return self._github

    @property
    def automations(self) -> SAAutomationRepository:
        return self._automations

    @property
    def webhooks(self) -> SAWebhookRepository:
        return self._webhooks

    @property
    def views(self) -> SAViewRepository:
        return self._views

    @property
    def watchers(self) -> SAWatcherRepository:
        return self._watchers

    @property
    def notifier(self) -> INotifier:
        return self._notifier

    @property
    def boards(self) -> SABoardRepository:
        return self._boards

    @property
    def lists(self) -> SAListRepository:
        return self._lists

    @property
    def cards(self) -> SACardRepository:
        return self._cards

    @property
    def labels(self) -> SALabelRepository:
        return self._labels

    @property
    def checklist(self) -> SAChecklistRepository:
        return self._checklist

    @property
    def comments(self) -> SACommentRepository:
        return self._comments

    @property
    def worklogs(self) -> SAWorklogRepository:
        return self._worklogs

    @property
    def timers(self) -> SATimerRepository:
        return self._timers

    @property
    def attachments(self) -> SAAttachmentRepository:
        return self._attachments

    @property
    def activities(self) -> SAActivityRepository:
        return self._activities

    @property
    def workspace_roles(self) -> IWorkspaceRoles:
        return self._workspace_roles
