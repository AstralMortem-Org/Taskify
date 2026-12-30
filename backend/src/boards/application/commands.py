from dataclasses import dataclass
from datetime import date

from boards.domain.entities import CardFields, CardFilter
from boards.domain.enums import (
    AutomatedAction,
    BoardRole,
    CardField,
    CardType,
    ImportSource,
    LinkKind,
    ListCategory,
    Trigger,
)
from boards.domain.ids import (
    AttachmentID,
    AutomationID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    GitHubConnectionID,
    LabelID,
    LinkID,
    ListID,
    SprintID,
    ViewID,
    WebhookID,
    WorklogID,
)
from shared.application.commands import Command
from users.domain.ids import UserID
from workspaces.domain.ids import WorkspaceID


@dataclass(slots=True, frozen=True)
class CreateBoardCommand(Command):
    user_id: UserID
    # None: the first workspace the user may create boards in, or a new one.
    workspace_id: WorkspaceID | None
    is_shared: bool
    title: str
    key: str | None
    description: str | None
    background: str | None


@dataclass(slots=True, frozen=True)
class EditBoardCommand(Command):
    user_id: UserID
    board_id: BoardID
    title: str
    key: str | None
    description: str | None
    background: str | None


@dataclass(slots=True, frozen=True)
class DeleteBoardCommand(Command):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class SetBoardVisibilityCommand(Command):
    user_id: UserID
    board_id: BoardID
    is_public: bool
    is_shared: bool


@dataclass(slots=True, frozen=True)
class UploadedImage:
    data: bytes
    content_type: str


@dataclass(slots=True, frozen=True)
class SetBackgroundImageCommand(Command):
    user_id: UserID
    board_id: BoardID
    image: UploadedImage | None  # None: back to the colour


@dataclass(slots=True, frozen=True)
class SetCardLookCommand(Command):
    user_id: UserID
    board_id: BoardID
    hidden_fields: frozenset[CardField]


@dataclass(slots=True, frozen=True)
class MoveBoardCommand(Command):
    user_id: UserID
    board_id: BoardID
    workspace_id: WorkspaceID


@dataclass(slots=True, frozen=True)
class AddMemberCommand(Command):
    user_id: UserID
    board_id: BoardID
    member_id: UserID
    role: BoardRole


@dataclass(slots=True, frozen=True)
class RemoveMemberCommand(Command):
    user_id: UserID
    board_id: BoardID
    member_id: UserID


@dataclass(slots=True, frozen=True)
class CreateListCommand(Command):
    user_id: UserID
    board_id: BoardID
    title: str


@dataclass(slots=True, frozen=True)
class EditListCommand(Command):
    user_id: UserID
    list_id: ListID
    title: str
    category: ListCategory
    card_limit: int | None


@dataclass(slots=True, frozen=True)
class MoveListCommand(Command):
    user_id: UserID
    list_id: ListID
    position: int


@dataclass(slots=True, frozen=True)
class DeleteListCommand(Command):
    user_id: UserID
    list_id: ListID


@dataclass(slots=True, frozen=True)
class CreateCardCommand(Command):
    user_id: UserID
    list_id: ListID
    title: str
    description: str = ""
    type: CardType = CardType.TASK
    parent_id: CardID | None = None
    # Neither: into the active sprint if there is one, otherwise onto the board.
    sprint_id: SprintID | None = None
    in_backlog: bool = False


@dataclass(slots=True, frozen=True)
class EditCardCommand(Command):
    user_id: UserID
    card_id: CardID
    # The version of the card the user was looking at.
    version: int
    fields: CardFields


@dataclass(slots=True, frozen=True)
class MoveCardCommand(Command):
    user_id: UserID
    card_id: CardID
    list_id: ListID
    position: int


@dataclass(slots=True, frozen=True)
class DeleteCardCommand(Command):
    user_id: UserID
    card_id: CardID


@dataclass(slots=True, frozen=True)
class CreateLabelCommand(Command):
    user_id: UserID
    board_id: BoardID
    name: str
    color: str


@dataclass(slots=True, frozen=True)
class EditLabelCommand(Command):
    user_id: UserID
    label_id: LabelID
    name: str
    color: str


@dataclass(slots=True, frozen=True)
class DeleteLabelCommand(Command):
    user_id: UserID
    label_id: LabelID


@dataclass(slots=True, frozen=True)
class AddChecklistItemCommand(Command):
    user_id: UserID
    card_id: CardID
    title: str


@dataclass(slots=True, frozen=True)
class EditChecklistItemCommand(Command):
    user_id: UserID
    item_id: ChecklistItemID
    title: str
    is_done: bool


@dataclass(slots=True, frozen=True)
class DeleteChecklistItemCommand(Command):
    user_id: UserID
    item_id: ChecklistItemID


@dataclass(slots=True, frozen=True)
class AddCommentCommand(Command):
    user_id: UserID
    card_id: CardID
    body: str


@dataclass(slots=True, frozen=True)
class EditCommentCommand(Command):
    user_id: UserID
    comment_id: CommentID
    body: str


@dataclass(slots=True, frozen=True)
class DeleteCommentCommand(Command):
    user_id: UserID
    comment_id: CommentID


@dataclass(slots=True, frozen=True)
class LogWorkCommand(Command):
    user_id: UserID
    card_id: CardID
    day: date
    minutes: int
    note: str
    clear_timer: bool


@dataclass(slots=True, frozen=True)
class DeleteWorklogCommand(Command):
    user_id: UserID
    worklog_id: WorklogID


@dataclass(slots=True, frozen=True)
class RunTimerCommand(Command):
    user_id: UserID
    card_id: CardID
    run: bool  # or stop


@dataclass(slots=True, frozen=True)
class ClearTimerCommand(Command):
    user_id: UserID
    card_id: CardID


@dataclass(slots=True, frozen=True)
class AddAttachmentCommand(Command):
    user_id: UserID
    card_id: CardID
    filename: str
    content_type: str
    data: bytes


@dataclass(slots=True, frozen=True)
class DeleteAttachmentCommand(Command):
    user_id: UserID
    attachment_id: AttachmentID


@dataclass(slots=True, frozen=True)
class WatchCardCommand(Command):
    user_id: UserID
    card_id: CardID
    watch: bool


@dataclass(slots=True, frozen=True)
class RemindDueCardsCommand(Command):
    pass


@dataclass(slots=True, frozen=True)
class ArchiveCardCommand(Command):
    user_id: UserID
    card_id: CardID
    archive: bool  # False restores it


@dataclass(slots=True, frozen=True)
class SaveViewCommand(Command):
    user_id: UserID
    board_id: BoardID
    name: str
    filter: CardFilter


@dataclass(slots=True, frozen=True)
class DeleteViewCommand(Command):
    user_id: UserID
    view_id: ViewID


@dataclass(slots=True, frozen=True)
class PlanCardCommand(Command):
    """Into a sprint, the backlog, or (neither) onto the board."""

    user_id: UserID
    card_id: CardID
    sprint_id: SprintID | None
    in_backlog: bool
    position: int | None  # None: last


@dataclass(slots=True, frozen=True)
class CreateSprintCommand(Command):
    user_id: UserID
    board_id: BoardID
    name: str


@dataclass(slots=True, frozen=True)
class EditSprintCommand(Command):
    user_id: UserID
    sprint_id: SprintID
    name: str
    goal: str
    start_date: date | None
    end_date: date | None


@dataclass(slots=True, frozen=True)
class StartSprintCommand(Command):
    user_id: UserID
    sprint_id: SprintID


@dataclass(slots=True, frozen=True)
class CompleteSprintCommand(Command):
    user_id: UserID
    sprint_id: SprintID
    move_open_to: SprintID | None  # None: the backlog


@dataclass(slots=True, frozen=True)
class DeleteSprintCommand(Command):
    user_id: UserID
    sprint_id: SprintID


@dataclass(slots=True, frozen=True)
class LinkCardsCommand(Command):
    user_id: UserID
    kind: LinkKind
    source_id: CardID
    target_id: CardID


@dataclass(slots=True, frozen=True)
class UnlinkCardsCommand(Command):
    user_id: UserID
    link_id: LinkID


@dataclass(slots=True, frozen=True)
class AddAutomationCommand(Command):
    user_id: UserID
    board_id: BoardID
    trigger: Trigger
    trigger_list_id: ListID | None
    action: AutomatedAction
    value: str | None


@dataclass(slots=True, frozen=True)
class DeleteAutomationCommand(Command):
    user_id: UserID
    automation_id: AutomationID


@dataclass(slots=True, frozen=True)
class AddWebhookCommand(Command):
    user_id: UserID
    board_id: BoardID
    url: str


@dataclass(slots=True, frozen=True)
class DeleteWebhookCommand(Command):
    user_id: UserID
    webhook_id: WebhookID


@dataclass(slots=True, frozen=True)
class DeliverWebhooksCommand(Command):
    pass


@dataclass(slots=True, frozen=True)
class ConnectGitHubCommand(Command):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class DisconnectGitHubCommand(Command):
    user_id: UserID
    board_id: BoardID


@dataclass(slots=True, frozen=True)
class ReceiveGitHubEventCommand(Command):
    connection_id: GitHubConnectionID
    event: str
    signature: str
    body: bytes


@dataclass(slots=True, frozen=True)
class ImportBoardCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID | None
    source: ImportSource
    title: str | None  # None: as in the file
    data: bytes
