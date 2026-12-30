from typing import Self

from boards.application.ports.uow import IBoardUnitOfWork
from boards.infrastructure.repository import (
    SAActivityRepository,
    SAAttachmentRepository,
    SABoardRepository,
    SACardRepository,
    SAChecklistRepository,
    SACommentRepository,
    SALabelRepository,
    SAListRepository,
)
from shared.infrastructure.db.uow import SAUnitOfWork


class SABoardUnitOfWork(SAUnitOfWork, IBoardUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        # New ones per transaction, as each holds on to the session.
        self._boards = SABoardRepository(self.session)
        self._lists = SAListRepository(self.session)
        self._cards = SACardRepository(self.session)
        self._labels = SALabelRepository(self.session)
        self._checklist = SAChecklistRepository(self.session)
        self._comments = SACommentRepository(self.session)
        self._attachments = SAAttachmentRepository(self.session)
        self._activities = SAActivityRepository(self.session)
        return self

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
    def attachments(self) -> SAAttachmentRepository:
        return self._attachments

    @property
    def activities(self) -> SAActivityRepository:
        return self._activities
