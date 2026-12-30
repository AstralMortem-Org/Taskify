from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    ActivityResultDTO,
    AttachmentResultDTO,
    CardBriefResultDTO,
    CardDetailResultDTO,
    CardLinkResultDTO,
    CardResultDTO,
    ChecklistItemResultDTO,
    CommentResultDTO,
    DevLinkResultDTO,
    GetCardQuery,
    WorklogResultDTO,
)
from boards.domain.enums import BoardRight, LinkKind
from boards.domain.repository import CardCounts
from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO

# shortcut: only the latest entries are shown, page them once somebody needs older ones
ACTIVITY_LIMIT = 100


class GetCardQueryHandler(QueryHandler[GetCardQuery, CardDetailResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, query: GetCardQuery) -> CardDetailResultDTO:
        async with self._uow:
            card, _ = await access.get_card(
                self._uow, query.card_id, query.user_id, BoardRight.VIEW
            )
            checklist = await self._uow.checklist.list_by_card(card.id)
            comments = await self._uow.comments.list_by_card(card.id)
            worklogs = await self._uow.worklogs.list_by_card(card.id)
            attachments = await self._uow.attachments.list_by_card(card.id)
            watchers = await self._uow.watchers.list_by_card(card.id)
            children = await self._uow.cards.list_children(card.id)
            links = await self._uow.links.list_by_card(card.id)
            related = {
                other.id: CardBriefResultDTO.from_entity(other)
                for other in await self._uow.cards.list_by_ids(
                    {
                        *(link.source_id for link in links),
                        *(link.target_id for link in links),
                        *([card.parent_id] if card.parent_id else []),
                    }
                )
            }
            development = await self._uow.dev_links.list_by_card(card.id)
            activity = await self._uow.activities.list_by_card(card.id, ACTIVITY_LIMIT)
        user_ids = (
            {comment.author_id for comment in comments}
            | {item.author_id for item in worklogs}
            | {item.uploaded_by_id for item in attachments}
            | {item.actor_id for item in activity}
        )
        async with self._users_uow:
            people = await self._users_uow.users.list_by_ids(user_ids)
        counts = CardCounts(
            comments=len(comments),
            attachments=len(attachments),
            checklist_total=len(checklist),
            checklist_done=sum(item.is_done for item in checklist),
            subtasks_total=len(children),
            subtasks_done=sum(item.is_completed for item in children),
            blocked_by=sum(
                link.kind is LinkKind.BLOCKS
                and link.target_id == card.id
                and not related[link.source_id].is_completed
                for link in links
            ),
        )
        return CardDetailResultDTO(
            card=CardResultDTO.from_entity(card, counts),
            checklist=[ChecklistItemResultDTO.from_entity(item) for item in checklist],
            comments=[CommentResultDTO.from_entity(item) for item in comments],
            worklogs=[WorklogResultDTO.from_entity(item) for item in worklogs],
            attachments=[AttachmentResultDTO.from_entity(item) for item in attachments],
            activity=[ActivityResultDTO.from_entity(item) for item in activity],
            parent=related.get(card.parent_id) if card.parent_id else None,
            children=[CardBriefResultDTO.from_entity(item) for item in children],
            links=[
                CardLinkResultDTO(
                    id=link.id,
                    kind=link.kind,
                    is_source=link.source_id == card.id,
                    card=related[
                        link.target_id if link.source_id == card.id else link.source_id
                    ],
                )
                for link in links
            ],
            development=[
                DevLinkResultDTO(
                    kind=link.kind, url=link.url, title=link.title, state=link.state
                )
                for link in development
            ],
            is_watching=query.user_id in watchers,
            people=[UserSummaryResultDTO.from_entity(user) for user in people],
        )
