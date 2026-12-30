from typing import Annotated

from fastapi import Depends

from boards.application.handlers.add_attachment import AddAttachmentCommandHandler
from boards.application.handlers.add_automation import AddAutomationCommandHandler
from boards.application.handlers.add_checklist_item import (
    AddChecklistItemCommandHandler,
)
from boards.application.handlers.add_comment import AddCommentCommandHandler
from boards.application.handlers.add_member import AddMemberCommandHandler
from boards.application.handlers.add_webhook import AddWebhookCommandHandler
from boards.application.handlers.archive_card import ArchiveCardCommandHandler
from boards.application.handlers.clear_timer import ClearTimerCommandHandler
from boards.application.handlers.complete_sprint import CompleteSprintCommandHandler
from boards.application.handlers.connect_github import ConnectGitHubCommandHandler
from boards.application.handlers.create_board import CreateBoardCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.create_label import CreateLabelCommandHandler
from boards.application.handlers.create_list import CreateListCommandHandler
from boards.application.handlers.create_sprint import CreateSprintCommandHandler
from boards.application.handlers.delete_attachment import DeleteAttachmentCommandHandler
from boards.application.handlers.delete_automation import DeleteAutomationCommandHandler
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.delete_checklist_item import (
    DeleteChecklistItemCommandHandler,
)
from boards.application.handlers.delete_comment import DeleteCommentCommandHandler
from boards.application.handlers.delete_label import DeleteLabelCommandHandler
from boards.application.handlers.delete_list import DeleteListCommandHandler
from boards.application.handlers.delete_sprint import DeleteSprintCommandHandler
from boards.application.handlers.delete_view import DeleteViewCommandHandler
from boards.application.handlers.delete_webhook import DeleteWebhookCommandHandler
from boards.application.handlers.delete_worklog import DeleteWorklogCommandHandler
from boards.application.handlers.deliver_webhooks import DeliverWebhooksCommandHandler
from boards.application.handlers.disconnect_github import DisconnectGitHubCommandHandler
from boards.application.handlers.edit_board import EditBoardCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.edit_checklist_item import (
    EditChecklistItemCommandHandler,
)
from boards.application.handlers.edit_comment import EditCommentCommandHandler
from boards.application.handlers.edit_label import EditLabelCommandHandler
from boards.application.handlers.edit_list import EditListCommandHandler
from boards.application.handlers.edit_sprint import EditSprintCommandHandler
from boards.application.handlers.get_attachment_url import GetAttachmentUrlQueryHandler
from boards.application.handlers.get_background_url import GetBackgroundUrlQueryHandler
from boards.application.handlers.get_board import GetBoardQueryHandler
from boards.application.handlers.get_burndown import GetBurndownQueryHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.application.handlers.get_card_by_number import GetCardByNumberQueryHandler
from boards.application.handlers.get_cycle_time import GetCycleTimeQueryHandler
from boards.application.handlers.get_event_topics import GetEventTopicsQueryHandler
from boards.application.handlers.get_integrations import GetIntegrationsQueryHandler
from boards.application.handlers.get_public_board import GetPublicBoardQueryHandler
from boards.application.handlers.get_time_report import GetTimeReportQueryHandler
from boards.application.handlers.get_velocity import GetVelocityQueryHandler
from boards.application.handlers.import_board import ImportBoardCommandHandler
from boards.application.handlers.link_cards import LinkCardsCommandHandler
from boards.application.handlers.list_archived_cards import (
    ListArchivedCardsQueryHandler,
)
from boards.application.handlers.list_boards import ListBoardsQueryHandler
from boards.application.handlers.list_cards_to_plan import ListCardsToPlanQueryHandler
from boards.application.handlers.list_timers import ListTimersQueryHandler
from boards.application.handlers.log_work import LogWorkCommandHandler
from boards.application.handlers.move_board import MoveBoardCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.move_list import MoveListCommandHandler
from boards.application.handlers.plan_card import PlanCardCommandHandler
from boards.application.handlers.receive_github_event import (
    ReceiveGitHubEventCommandHandler,
)
from boards.application.handlers.remind_due_cards import RemindDueCardsCommandHandler
from boards.application.handlers.remove_member import RemoveMemberCommandHandler
from boards.application.handlers.run_timer import RunTimerCommandHandler
from boards.application.handlers.save_view import SaveViewCommandHandler
from boards.application.handlers.search_cards import SearchCardsQueryHandler
from boards.application.handlers.set_background_image import (
    SetBackgroundImageCommandHandler,
)
from boards.application.handlers.set_board_visibility import (
    SetBoardVisibilityCommandHandler,
)
from boards.application.handlers.set_card_look import SetCardLookCommandHandler
from boards.application.handlers.start_sprint import StartSprintCommandHandler
from boards.application.handlers.unlink_cards import UnlinkCardsCommandHandler
from boards.application.handlers.watch_card import WatchCardCommandHandler
from boards.application.ports.secrets import ISecrets
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.ports.webhook_sender import IWebhookSender
from boards.infrastructure.secrets import DerivedSecrets
from boards.infrastructure.uow import SABoardUnitOfWork
from boards.infrastructure.webhook_sender import PinnedWebhookSender
from notifications.presentation.providers import notifier
from shared.presentation.http.wiring import (
    ContainerDep,
    EventPublisherDep,
    OptionalStorageDep,
    StorageDep,
)
from users.presentation.providers import UOWDep as UsersUOWDep
from workspaces.presentation.providers import UOWDep as WorkspacesUOWDep
from workspaces.presentation.providers import workspace_roles

# ============ ADAPTERS ======================================


async def get_uow(container: ContainerDep, events: EventPublisherDep):
    return SABoardUnitOfWork(container.session_maker, workspace_roles, notifier, events)


UOWDep = Annotated[IBoardUnitOfWork, Depends(get_uow)]

# ============ HANDLERS ======================================


async def create_board_command_handler(uow: UOWDep, workspaces_uow: WorkspacesUOWDep):
    return CreateBoardCommandHandler(uow, workspaces_uow)


CreateBoardCommandHandlerDep = Annotated[
    CreateBoardCommandHandler, Depends(create_board_command_handler)
]


async def edit_board_command_handler(uow: UOWDep):
    return EditBoardCommandHandler(uow)


EditBoardCommandHandlerDep = Annotated[
    EditBoardCommandHandler, Depends(edit_board_command_handler)
]


async def delete_board_command_handler(uow: UOWDep, storage: OptionalStorageDep):
    return DeleteBoardCommandHandler(uow, storage)


DeleteBoardCommandHandlerDep = Annotated[
    DeleteBoardCommandHandler, Depends(delete_board_command_handler)
]


async def set_board_visibility_command_handler(uow: UOWDep):
    return SetBoardVisibilityCommandHandler(uow)


SetBoardVisibilityCommandHandlerDep = Annotated[
    SetBoardVisibilityCommandHandler, Depends(set_board_visibility_command_handler)
]


async def set_background_image_command_handler(uow: UOWDep, storage: StorageDep):
    return SetBackgroundImageCommandHandler(uow, storage)


SetBackgroundImageCommandHandlerDep = Annotated[
    SetBackgroundImageCommandHandler, Depends(set_background_image_command_handler)
]


async def get_background_url_query_handler(storage: StorageDep):
    return GetBackgroundUrlQueryHandler(storage)


GetBackgroundUrlQueryHandlerDep = Annotated[
    GetBackgroundUrlQueryHandler, Depends(get_background_url_query_handler)
]


async def set_card_look_command_handler(uow: UOWDep):
    return SetCardLookCommandHandler(uow)


SetCardLookCommandHandlerDep = Annotated[
    SetCardLookCommandHandler, Depends(set_card_look_command_handler)
]


async def add_member_command_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return AddMemberCommandHandler(uow, users_uow)


AddMemberCommandHandlerDep = Annotated[
    AddMemberCommandHandler, Depends(add_member_command_handler)
]


async def remove_member_command_handler(uow: UOWDep):
    return RemoveMemberCommandHandler(uow)


RemoveMemberCommandHandlerDep = Annotated[
    RemoveMemberCommandHandler, Depends(remove_member_command_handler)
]


async def create_list_command_handler(uow: UOWDep):
    return CreateListCommandHandler(uow)


CreateListCommandHandlerDep = Annotated[
    CreateListCommandHandler, Depends(create_list_command_handler)
]


async def edit_list_command_handler(uow: UOWDep):
    return EditListCommandHandler(uow)


EditListCommandHandlerDep = Annotated[
    EditListCommandHandler, Depends(edit_list_command_handler)
]


async def move_list_command_handler(uow: UOWDep):
    return MoveListCommandHandler(uow)


MoveListCommandHandlerDep = Annotated[
    MoveListCommandHandler, Depends(move_list_command_handler)
]


async def delete_list_command_handler(uow: UOWDep, storage: OptionalStorageDep):
    return DeleteListCommandHandler(uow, storage)


DeleteListCommandHandlerDep = Annotated[
    DeleteListCommandHandler, Depends(delete_list_command_handler)
]


async def create_card_command_handler(uow: UOWDep):
    return CreateCardCommandHandler(uow)


CreateCardCommandHandlerDep = Annotated[
    CreateCardCommandHandler, Depends(create_card_command_handler)
]


async def edit_card_command_handler(uow: UOWDep):
    return EditCardCommandHandler(uow)


EditCardCommandHandlerDep = Annotated[
    EditCardCommandHandler, Depends(edit_card_command_handler)
]


async def move_card_command_handler(uow: UOWDep):
    return MoveCardCommandHandler(uow)


MoveCardCommandHandlerDep = Annotated[
    MoveCardCommandHandler, Depends(move_card_command_handler)
]


async def delete_card_command_handler(uow: UOWDep, storage: OptionalStorageDep):
    return DeleteCardCommandHandler(uow, storage)


DeleteCardCommandHandlerDep = Annotated[
    DeleteCardCommandHandler, Depends(delete_card_command_handler)
]


async def list_boards_query_handler(uow: UOWDep):
    return ListBoardsQueryHandler(uow)


ListBoardsQueryHandlerDep = Annotated[
    ListBoardsQueryHandler, Depends(list_boards_query_handler)
]


async def get_board_query_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return GetBoardQueryHandler(uow, users_uow)


GetBoardQueryHandlerDep = Annotated[
    GetBoardQueryHandler, Depends(get_board_query_handler)
]


async def get_public_board_query_handler(uow: UOWDep):
    return GetPublicBoardQueryHandler(uow)


GetPublicBoardQueryHandlerDep = Annotated[
    GetPublicBoardQueryHandler, Depends(get_public_board_query_handler)
]


async def create_label_command_handler(uow: UOWDep):
    return CreateLabelCommandHandler(uow)


CreateLabelCommandHandlerDep = Annotated[
    CreateLabelCommandHandler, Depends(create_label_command_handler)
]


async def edit_label_command_handler(uow: UOWDep):
    return EditLabelCommandHandler(uow)


EditLabelCommandHandlerDep = Annotated[
    EditLabelCommandHandler, Depends(edit_label_command_handler)
]


async def delete_label_command_handler(uow: UOWDep):
    return DeleteLabelCommandHandler(uow)


DeleteLabelCommandHandlerDep = Annotated[
    DeleteLabelCommandHandler, Depends(delete_label_command_handler)
]


async def add_checklist_item_command_handler(uow: UOWDep):
    return AddChecklistItemCommandHandler(uow)


AddChecklistItemCommandHandlerDep = Annotated[
    AddChecklistItemCommandHandler, Depends(add_checklist_item_command_handler)
]


async def edit_checklist_item_command_handler(uow: UOWDep):
    return EditChecklistItemCommandHandler(uow)


EditChecklistItemCommandHandlerDep = Annotated[
    EditChecklistItemCommandHandler, Depends(edit_checklist_item_command_handler)
]


async def delete_checklist_item_command_handler(uow: UOWDep):
    return DeleteChecklistItemCommandHandler(uow)


DeleteChecklistItemCommandHandlerDep = Annotated[
    DeleteChecklistItemCommandHandler, Depends(delete_checklist_item_command_handler)
]


async def add_comment_command_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return AddCommentCommandHandler(uow, users_uow)


AddCommentCommandHandlerDep = Annotated[
    AddCommentCommandHandler, Depends(add_comment_command_handler)
]


async def edit_comment_command_handler(uow: UOWDep):
    return EditCommentCommandHandler(uow)


EditCommentCommandHandlerDep = Annotated[
    EditCommentCommandHandler, Depends(edit_comment_command_handler)
]


async def delete_comment_command_handler(uow: UOWDep):
    return DeleteCommentCommandHandler(uow)


DeleteCommentCommandHandlerDep = Annotated[
    DeleteCommentCommandHandler, Depends(delete_comment_command_handler)
]


async def add_attachment_command_handler(uow: UOWDep, storage: StorageDep):
    return AddAttachmentCommandHandler(uow, storage)


AddAttachmentCommandHandlerDep = Annotated[
    AddAttachmentCommandHandler, Depends(add_attachment_command_handler)
]


async def delete_attachment_command_handler(uow: UOWDep, storage: OptionalStorageDep):
    return DeleteAttachmentCommandHandler(uow, storage)


DeleteAttachmentCommandHandlerDep = Annotated[
    DeleteAttachmentCommandHandler, Depends(delete_attachment_command_handler)
]


async def get_attachment_url_query_handler(uow: UOWDep, storage: StorageDep):
    return GetAttachmentUrlQueryHandler(uow, storage)


GetAttachmentUrlQueryHandlerDep = Annotated[
    GetAttachmentUrlQueryHandler, Depends(get_attachment_url_query_handler)
]


async def get_card_query_handler(uow: UOWDep, users_uow: UsersUOWDep):
    return GetCardQueryHandler(uow, users_uow)


GetCardQueryHandlerDep = Annotated[GetCardQueryHandler, Depends(get_card_query_handler)]


async def move_board_command_handler(uow: UOWDep):
    return MoveBoardCommandHandler(uow)


MoveBoardCommandHandlerDep = Annotated[
    MoveBoardCommandHandler, Depends(move_board_command_handler)
]


async def watch_card_command_handler(uow: UOWDep):
    return WatchCardCommandHandler(uow)


WatchCardCommandHandlerDep = Annotated[
    WatchCardCommandHandler, Depends(watch_card_command_handler)
]


async def remind_due_cards_command_handler(uow: UOWDep):
    return RemindDueCardsCommandHandler(uow)


RemindDueCardsCommandHandlerDep = Annotated[
    RemindDueCardsCommandHandler, Depends(remind_due_cards_command_handler)
]


async def get_event_topics_query_handler(uow: UOWDep):
    return GetEventTopicsQueryHandler(uow)


GetEventTopicsQueryHandlerDep = Annotated[
    GetEventTopicsQueryHandler, Depends(get_event_topics_query_handler)
]


async def archive_card_command_handler(uow: UOWDep):
    return ArchiveCardCommandHandler(uow)


ArchiveCardCommandHandlerDep = Annotated[
    ArchiveCardCommandHandler, Depends(archive_card_command_handler)
]


async def list_archived_cards_query_handler(uow: UOWDep):
    return ListArchivedCardsQueryHandler(uow)


ListArchivedCardsQueryHandlerDep = Annotated[
    ListArchivedCardsQueryHandler, Depends(list_archived_cards_query_handler)
]


async def search_cards_query_handler(uow: UOWDep):
    return SearchCardsQueryHandler(uow)


SearchCardsQueryHandlerDep = Annotated[
    SearchCardsQueryHandler, Depends(search_cards_query_handler)
]


async def save_view_command_handler(uow: UOWDep):
    return SaveViewCommandHandler(uow)


SaveViewCommandHandlerDep = Annotated[
    SaveViewCommandHandler, Depends(save_view_command_handler)
]


async def delete_view_command_handler(uow: UOWDep):
    return DeleteViewCommandHandler(uow)


DeleteViewCommandHandlerDep = Annotated[
    DeleteViewCommandHandler, Depends(delete_view_command_handler)
]


async def list_cards_to_plan_query_handler(uow: UOWDep):
    return ListCardsToPlanQueryHandler(uow)


ListCardsToPlanQueryHandlerDep = Annotated[
    ListCardsToPlanQueryHandler, Depends(list_cards_to_plan_query_handler)
]


async def get_card_by_number_query_handler(uow: UOWDep):
    return GetCardByNumberQueryHandler(uow)


GetCardByNumberQueryHandlerDep = Annotated[
    GetCardByNumberQueryHandler, Depends(get_card_by_number_query_handler)
]


async def create_sprint_command_handler(uow: UOWDep):
    return CreateSprintCommandHandler(uow)


CreateSprintCommandHandlerDep = Annotated[
    CreateSprintCommandHandler, Depends(create_sprint_command_handler)
]


async def edit_sprint_command_handler(uow: UOWDep):
    return EditSprintCommandHandler(uow)


EditSprintCommandHandlerDep = Annotated[
    EditSprintCommandHandler, Depends(edit_sprint_command_handler)
]


async def start_sprint_command_handler(uow: UOWDep):
    return StartSprintCommandHandler(uow)


StartSprintCommandHandlerDep = Annotated[
    StartSprintCommandHandler, Depends(start_sprint_command_handler)
]


async def complete_sprint_command_handler(uow: UOWDep):
    return CompleteSprintCommandHandler(uow)


CompleteSprintCommandHandlerDep = Annotated[
    CompleteSprintCommandHandler, Depends(complete_sprint_command_handler)
]


async def delete_sprint_command_handler(uow: UOWDep):
    return DeleteSprintCommandHandler(uow)


DeleteSprintCommandHandlerDep = Annotated[
    DeleteSprintCommandHandler, Depends(delete_sprint_command_handler)
]


async def plan_card_command_handler(uow: UOWDep):
    return PlanCardCommandHandler(uow)


PlanCardCommandHandlerDep = Annotated[
    PlanCardCommandHandler, Depends(plan_card_command_handler)
]


async def link_cards_command_handler(uow: UOWDep):
    return LinkCardsCommandHandler(uow)


LinkCardsCommandHandlerDep = Annotated[
    LinkCardsCommandHandler, Depends(link_cards_command_handler)
]


async def unlink_cards_command_handler(uow: UOWDep):
    return UnlinkCardsCommandHandler(uow)


UnlinkCardsCommandHandlerDep = Annotated[
    UnlinkCardsCommandHandler, Depends(unlink_cards_command_handler)
]


async def get_burndown_query_handler(uow: UOWDep):
    return GetBurndownQueryHandler(uow)


GetBurndownQueryHandlerDep = Annotated[
    GetBurndownQueryHandler, Depends(get_burndown_query_handler)
]


async def get_velocity_query_handler(uow: UOWDep):
    return GetVelocityQueryHandler(uow)


GetVelocityQueryHandlerDep = Annotated[
    GetVelocityQueryHandler, Depends(get_velocity_query_handler)
]


async def get_cycle_time_query_handler(uow: UOWDep):
    return GetCycleTimeQueryHandler(uow)


GetCycleTimeQueryHandlerDep = Annotated[
    GetCycleTimeQueryHandler, Depends(get_cycle_time_query_handler)
]


async def get_secrets(container: ContainerDep):
    return DerivedSecrets(container.config.jwt.secret_key.get_secret_value())


SecretsDep = Annotated[ISecrets, Depends(get_secrets)]


async def get_webhook_sender():
    return PinnedWebhookSender()


WebhookSenderDep = Annotated[IWebhookSender, Depends(get_webhook_sender)]


async def add_automation_handler(uow: UOWDep):
    return AddAutomationCommandHandler(uow)


AddAutomationCommandHandlerDep = Annotated[
    AddAutomationCommandHandler, Depends(add_automation_handler)
]


async def delete_automation_handler(uow: UOWDep):
    return DeleteAutomationCommandHandler(uow)


DeleteAutomationCommandHandlerDep = Annotated[
    DeleteAutomationCommandHandler, Depends(delete_automation_handler)
]


async def add_webhook_handler(
    uow: UOWDep, secrets: SecretsDep, sender: WebhookSenderDep
):
    return AddWebhookCommandHandler(uow, secrets, sender)


AddWebhookCommandHandlerDep = Annotated[
    AddWebhookCommandHandler, Depends(add_webhook_handler)
]


async def delete_webhook_handler(uow: UOWDep):
    return DeleteWebhookCommandHandler(uow)


DeleteWebhookCommandHandlerDep = Annotated[
    DeleteWebhookCommandHandler, Depends(delete_webhook_handler)
]


async def deliver_webhooks_handler(
    uow: UOWDep, secrets: SecretsDep, sender: WebhookSenderDep
):
    return DeliverWebhooksCommandHandler(uow, secrets, sender)


DeliverWebhooksCommandHandlerDep = Annotated[
    DeliverWebhooksCommandHandler, Depends(deliver_webhooks_handler)
]


async def connect_github_handler(uow: UOWDep, secrets: SecretsDep):
    return ConnectGitHubCommandHandler(uow, secrets)


ConnectGitHubCommandHandlerDep = Annotated[
    ConnectGitHubCommandHandler, Depends(connect_github_handler)
]


async def disconnect_github_handler(uow: UOWDep):
    return DisconnectGitHubCommandHandler(uow)


DisconnectGitHubCommandHandlerDep = Annotated[
    DisconnectGitHubCommandHandler, Depends(disconnect_github_handler)
]


async def receive_github_event_handler(uow: UOWDep, secrets: SecretsDep):
    return ReceiveGitHubEventCommandHandler(uow, secrets)


ReceiveGitHubEventCommandHandlerDep = Annotated[
    ReceiveGitHubEventCommandHandler, Depends(receive_github_event_handler)
]


async def import_board_handler(uow: UOWDep, workspaces_uow: WorkspacesUOWDep):
    return ImportBoardCommandHandler(uow, workspaces_uow)


ImportBoardCommandHandlerDep = Annotated[
    ImportBoardCommandHandler, Depends(import_board_handler)
]


async def get_integrations_handler(uow: UOWDep):
    return GetIntegrationsQueryHandler(uow)


GetIntegrationsQueryHandlerDep = Annotated[
    GetIntegrationsQueryHandler, Depends(get_integrations_handler)
]


async def log_work_command_handler(uow: UOWDep):
    return LogWorkCommandHandler(uow)


LogWorkCommandHandlerDep = Annotated[
    LogWorkCommandHandler, Depends(log_work_command_handler)
]


async def delete_worklog_command_handler(uow: UOWDep):
    return DeleteWorklogCommandHandler(uow)


DeleteWorklogCommandHandlerDep = Annotated[
    DeleteWorklogCommandHandler, Depends(delete_worklog_command_handler)
]


async def run_timer_command_handler(uow: UOWDep):
    return RunTimerCommandHandler(uow)


RunTimerCommandHandlerDep = Annotated[
    RunTimerCommandHandler, Depends(run_timer_command_handler)
]


async def clear_timer_command_handler(uow: UOWDep):
    return ClearTimerCommandHandler(uow)


ClearTimerCommandHandlerDep = Annotated[
    ClearTimerCommandHandler, Depends(clear_timer_command_handler)
]


async def list_timers_query_handler(uow: UOWDep):
    return ListTimersQueryHandler(uow)


ListTimersQueryHandlerDep = Annotated[
    ListTimersQueryHandler, Depends(list_timers_query_handler)
]


async def get_time_report_query_handler(
    uow: UOWDep, users_uow: UsersUOWDep, workspaces_uow: WorkspacesUOWDep
):
    return GetTimeReportQueryHandler(uow, users_uow, workspaces_uow)


GetTimeReportQueryHandlerDep = Annotated[
    GetTimeReportQueryHandler, Depends(get_time_report_query_handler)
]
