import uuid
from datetime import date
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Form, Header, Path, Query, Request, UploadFile, status
from fastapi.responses import RedirectResponse, StreamingResponse

from boards.application.commands import (
    AddAttachmentCommand,
    ArchiveCardCommand,
    ClearTimerCommand,
    CompleteSprintCommand,
    ConnectGitHubCommand,
    CreateSprintCommand,
    DeleteAttachmentCommand,
    DeleteAutomationCommand,
    DeleteBoardCommand,
    DeleteCardCommand,
    DeleteChecklistItemCommand,
    DeleteCommentCommand,
    DeleteLabelCommand,
    DeleteListCommand,
    DeleteSprintCommand,
    DeleteViewCommand,
    DeleteWebhookCommand,
    DeleteWorklogCommand,
    DisconnectGitHubCommand,
    ImportBoardCommand,
    ReceiveGitHubEventCommand,
    RemoveMemberCommand,
    RunTimerCommand,
    SetBackgroundImageCommand,
    StartSprintCommand,
    UnlinkCardsCommand,
    UploadedImage,
    WatchCardCommand,
)
from boards.application.exceptions import ImportTooLarge
from boards.application.handlers.add_attachment import MAX_ATTACHMENT_BYTES
from boards.application.handlers.import_board import MAX_IMPORT_BYTES
from boards.application.handlers.set_background_image import MAX_BACKGROUND_BYTES
from boards.application.queries import (
    GetAttachmentUrlQuery,
    GetBackgroundUrlQuery,
    GetBoardQuery,
    GetBurndownQuery,
    GetCardByNumberQuery,
    GetCardQuery,
    GetCycleTimeQuery,
    GetEventTopicsQuery,
    GetIntegrationsQuery,
    GetPublicBoardQuery,
    GetTimeReportQuery,
    GetVelocityQuery,
    ListArchivedCardsQuery,
    ListBoardsQuery,
    ListCardsToPlanQuery,
    ListTimersQuery,
    SearchCardsQuery,
)
from boards.domain.enums import ImportSource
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
from boards.presentation import providers, schemas
from shared.presentation.http.wiring import ContainerDep
from users.domain.ids import UserID
from users.presentation.security import UIDDep
from workspaces.domain.ids import WorkspaceID

boards_router = APIRouter(prefix="/boards", tags=["Boards"])
lists_router = APIRouter(prefix="/lists", tags=["Lists"])
cards_router = APIRouter(prefix="/cards", tags=["Cards"])
labels_router = APIRouter(prefix="/labels", tags=["Labels"])
checklist_router = APIRouter(prefix="/checklist-items", tags=["Cards"])
comments_router = APIRouter(prefix="/comments", tags=["Comments"])
worklogs_router = APIRouter(prefix="/worklogs", tags=["Time tracking"])
timers_router = APIRouter(prefix="/timers", tags=["Time tracking"])
attachments_router = APIRouter(prefix="/attachments", tags=["Attachments"])
views_router = APIRouter(prefix="/views", tags=["Boards"])
sprints_router = APIRouter(prefix="/sprints", tags=["Sprints"])
links_router = APIRouter(prefix="/links", tags=["Cards"])
automations_router = APIRouter(prefix="/automations", tags=["Integrations"])
webhooks_router = APIRouter(prefix="/webhooks", tags=["Integrations"])
github_router = APIRouter(prefix="/github", tags=["Integrations"])
events_router = APIRouter(prefix="/events", tags=["Events"])

board_routers = (
    boards_router,
    lists_router,
    cards_router,
    labels_router,
    checklist_router,
    comments_router,
    worklogs_router,
    timers_router,
    attachments_router,
    views_router,
    sprints_router,
    links_router,
    automations_router,
    webhooks_router,
    github_router,
    events_router,
)


@boards_router.get("", response_model=list[schemas.ListedBoardResponse])
async def list_boards(uid: UIDDep, handler: providers.ListBoardsQueryHandlerDep):
    result = await handler.handle(ListBoardsQuery(user_id=uid))
    return [schemas.ListedBoardResponse.from_listed(item) for item in result]


@boards_router.post(
    "", response_model=schemas.BoardResponse, status_code=status.HTTP_201_CREATED
)
async def create_board(
    body: schemas.CreateBoardRequest,
    uid: UIDDep,
    handler: providers.CreateBoardCommandHandlerDep,
):
    result = await handler.handle(body.to_create_dto(uid))
    return schemas.BoardResponse.from_dto(result)


@boards_router.get("/public/{public_hash}", response_model=schemas.PublicBoardResponse)
async def get_public_board(
    public_hash: str, handler: providers.GetPublicBoardQueryHandlerDep
):
    result = await handler.handle(GetPublicBoardQuery(public_hash=public_hash))
    return schemas.PublicBoardResponse.from_dto(result)


@boards_router.get("/{board_id}", response_model=schemas.BoardDetailResponse)
async def get_board(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.GetBoardQueryHandlerDep
):
    result = await handler.handle(
        GetBoardQuery(user_id=uid, board_id=BoardID(board_id))
    )
    return schemas.BoardDetailResponse.from_detail(result)


@boards_router.put("/{board_id}", response_model=schemas.BoardResponse)
async def edit_board(
    board_id: uuid.UUID,
    body: schemas.BoardRequest,
    uid: UIDDep,
    handler: providers.EditBoardCommandHandlerDep,
):
    result = await handler.handle(body.to_edit_dto(uid, board_id))
    return schemas.BoardResponse.from_dto(result)


@boards_router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteBoardCommandHandlerDep
):
    await handler.handle(DeleteBoardCommand(user_id=uid, board_id=BoardID(board_id)))


@boards_router.put("/{board_id}/visibility", response_model=schemas.BoardResponse)
async def set_board_visibility(
    board_id: uuid.UUID,
    body: schemas.BoardVisibilityRequest,
    uid: UIDDep,
    handler: providers.SetBoardVisibilityCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.BoardResponse.from_dto(result)


@boards_router.put("/{board_id}/background-image", response_model=schemas.BoardResponse)
async def set_background_image(
    board_id: uuid.UUID,
    file: UploadFile,
    uid: UIDDep,
    handler: providers.SetBackgroundImageCommandHandlerDep,
):
    image = UploadedImage(
        data=await file.read(MAX_BACKGROUND_BYTES + 1),
        content_type=file.content_type or "",
    )
    result = await handler.handle(
        SetBackgroundImageCommand(uid, BoardID(board_id), image)
    )
    return schemas.BoardResponse.from_dto(result)


@boards_router.delete(
    "/{board_id}/background-image", response_model=schemas.BoardResponse
)
async def remove_background_image(
    board_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.SetBackgroundImageCommandHandlerDep,
):
    result = await handler.handle(
        SetBackgroundImageCommand(uid, BoardID(board_id), None)
    )
    return schemas.BoardResponse.from_dto(result)


# No auth: CSS cannot send a bearer token, and public boards have none.
@boards_router.get("/backgrounds/{name}", response_class=RedirectResponse)
async def get_background_image(
    name: Annotated[str, Path(pattern=r"^[0-9a-f]{32}\.[a-z]{3,4}$")],
    handler: providers.GetBackgroundUrlQueryHandlerDep,
):
    url = await handler.handle(GetBackgroundUrlQuery(name=name))
    return RedirectResponse(url, headers={"Cache-Control": "private, max-age=300"})


@boards_router.put("/{board_id}/card-look", response_model=schemas.BoardResponse)
async def set_card_look(
    board_id: uuid.UUID,
    body: schemas.CardLookRequest,
    uid: UIDDep,
    handler: providers.SetCardLookCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.BoardResponse.from_dto(result)


@boards_router.put("/{board_id}/workspace", response_model=schemas.BoardResponse)
async def move_board(
    board_id: uuid.UUID,
    body: schemas.MoveBoardRequest,
    uid: UIDDep,
    handler: providers.MoveBoardCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.BoardResponse.from_dto(result)


@boards_router.put(
    "/{board_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def add_member(
    board_id: uuid.UUID,
    member_id: uuid.UUID,
    body: schemas.BoardMemberRequest,
    uid: UIDDep,
    handler: providers.AddMemberCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, board_id, member_id))


@boards_router.delete(
    "/{board_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_member(
    board_id: uuid.UUID,
    member_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.RemoveMemberCommandHandlerDep,
):
    await handler.handle(
        RemoveMemberCommand(
            user_id=uid, board_id=BoardID(board_id), member_id=UserID(member_id)
        )
    )


@boards_router.post(
    "/{board_id}/lists",
    response_model=schemas.ListResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_list(
    board_id: uuid.UUID,
    body: schemas.ListRequest,
    uid: UIDDep,
    handler: providers.CreateListCommandHandlerDep,
):
    result = await handler.handle(body.to_create_dto(uid, board_id))
    return schemas.ListResponse.from_dto(result)


@lists_router.put("/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
async def edit_list(
    list_id: uuid.UUID,
    body: schemas.EditListRequest,
    uid: UIDDep,
    handler: providers.EditListCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, list_id))


@lists_router.post("/{list_id}/move", status_code=status.HTTP_204_NO_CONTENT)
async def move_list(
    list_id: uuid.UUID,
    body: schemas.MoveListRequest,
    uid: UIDDep,
    handler: providers.MoveListCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, list_id))


@lists_router.delete("/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_list(
    list_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteListCommandHandlerDep
):
    await handler.handle(DeleteListCommand(user_id=uid, list_id=ListID(list_id)))


@lists_router.post(
    "/{list_id}/cards",
    response_model=schemas.CardResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_card(
    list_id: uuid.UUID,
    body: schemas.CreateCardRequest,
    uid: UIDDep,
    handler: providers.CreateCardCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, list_id))
    return schemas.CardResponse.from_dto(result)


@cards_router.put("/{card_id}", response_model=schemas.CardResponse)
async def edit_card(
    card_id: uuid.UUID,
    body: schemas.EditCardRequest,
    uid: UIDDep,
    handler: providers.EditCardCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, card_id))
    return schemas.CardResponse.from_dto(result)


@cards_router.post("/{card_id}/move", response_model=schemas.CardResponse)
async def move_card(
    card_id: uuid.UUID,
    body: schemas.MoveCardRequest,
    uid: UIDDep,
    handler: providers.MoveCardCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, card_id))
    return schemas.CardResponse.from_dto(result)


@cards_router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteCardCommandHandlerDep
):
    await handler.handle(DeleteCardCommand(user_id=uid, card_id=CardID(card_id)))


@cards_router.get("/{card_id}", response_model=schemas.CardDetailResponse)
async def get_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.GetCardQueryHandlerDep
):
    result = await handler.handle(GetCardQuery(user_id=uid, card_id=CardID(card_id)))
    return schemas.CardDetailResponse.from_detail(result)


@boards_router.post(
    "/{board_id}/labels",
    response_model=schemas.LabelResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_label(
    board_id: uuid.UUID,
    body: schemas.LabelRequest,
    uid: UIDDep,
    handler: providers.CreateLabelCommandHandlerDep,
):
    result = await handler.handle(body.to_create_dto(uid, board_id))
    return schemas.LabelResponse.from_dto(result)


@labels_router.put(
    "/{label_id}",
    response_model=schemas.LabelResponse,
)
async def edit_label(
    label_id: uuid.UUID,
    body: schemas.LabelRequest,
    uid: UIDDep,
    handler: providers.EditLabelCommandHandlerDep,
):
    result = await handler.handle(body.to_edit_dto(uid, label_id))
    return schemas.LabelResponse.from_dto(result)


@labels_router.delete("/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_label(
    label_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteLabelCommandHandlerDep
):
    await handler.handle(DeleteLabelCommand(user_id=uid, label_id=LabelID(label_id)))


@cards_router.post(
    "/{card_id}/checklist",
    response_model=schemas.ChecklistItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_checklist_item(
    card_id: uuid.UUID,
    body: schemas.AddChecklistItemRequest,
    uid: UIDDep,
    handler: providers.AddChecklistItemCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, card_id))
    return schemas.ChecklistItemResponse.from_dto(result)


@checklist_router.put(
    "/{item_id}",
    response_model=schemas.ChecklistItemResponse,
)
async def edit_checklist_item(
    item_id: uuid.UUID,
    body: schemas.EditChecklistItemRequest,
    uid: UIDDep,
    handler: providers.EditChecklistItemCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, item_id))
    return schemas.ChecklistItemResponse.from_dto(result)


@checklist_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_checklist_item(
    item_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteChecklistItemCommandHandlerDep,
):
    await handler.handle(
        DeleteChecklistItemCommand(user_id=uid, item_id=ChecklistItemID(item_id))
    )


@cards_router.post(
    "/{card_id}/comments",
    response_model=schemas.CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    card_id: uuid.UUID,
    body: schemas.CommentRequest,
    uid: UIDDep,
    handler: providers.AddCommentCommandHandlerDep,
):
    result = await handler.handle(body.to_create_dto(uid, card_id))
    return schemas.CommentResponse.from_dto(result)


@comments_router.put(
    "/{comment_id}",
    response_model=schemas.CommentResponse,
)
async def edit_comment(
    comment_id: uuid.UUID,
    body: schemas.CommentRequest,
    uid: UIDDep,
    handler: providers.EditCommentCommandHandlerDep,
):
    result = await handler.handle(body.to_edit_dto(uid, comment_id))
    return schemas.CommentResponse.from_dto(result)


@comments_router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteCommentCommandHandlerDep,
):
    await handler.handle(
        DeleteCommentCommand(user_id=uid, comment_id=CommentID(comment_id))
    )


@cards_router.post(
    "/{card_id}/worklogs",
    response_model=schemas.WorklogResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Time tracking"],
)
async def log_work(
    card_id: uuid.UUID,
    body: schemas.WorklogRequest,
    uid: UIDDep,
    handler: providers.LogWorkCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, card_id))
    return schemas.WorklogResponse.from_dto(result)


@worklogs_router.delete("/{worklog_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_worklog(
    worklog_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteWorklogCommandHandlerDep,
):
    await handler.handle(
        DeleteWorklogCommand(user_id=uid, worklog_id=WorklogID(worklog_id))
    )


@worklogs_router.get("/report", response_model=schemas.TimeReportResponse)
async def get_time_report(
    workspace_id: uuid.UUID,
    start: Annotated[date, Query(ge=date(2000, 1, 1), le=date(2100, 1, 1))],
    days: Annotated[int, Query(ge=1, le=366)],
    uid: UIDDep,
    handler: providers.GetTimeReportQueryHandlerDep,
    member_id: uuid.UUID | None = None,
):
    """Time logged in a workspace per person and day, and per card for one person."""
    result = await handler.handle(
        GetTimeReportQuery(
            user_id=uid,
            workspace_id=WorkspaceID(workspace_id),
            start=start,
            days=days,
            member_id=UserID(member_id) if member_id else None,
        )
    )
    return schemas.TimeReportResponse.from_dto(result)


@timers_router.get("", response_model=list[schemas.TimerResponse])
async def list_timers(uid: UIDDep, handler: providers.ListTimersQueryHandlerDep):
    result = await handler.handle(ListTimersQuery(user_id=uid))
    return [schemas.TimerResponse.from_dto(item) for item in result]


@timers_router.put("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def run_timer(
    card_id: uuid.UUID,
    body: schemas.TimerRequest,
    uid: UIDDep,
    handler: providers.RunTimerCommandHandlerDep,
):
    """Starts or stops the user's own timer; starting again goes on counting."""
    await handler.handle(
        RunTimerCommand(user_id=uid, card_id=CardID(card_id), run=body.is_running)
    )


@timers_router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def clear_timer(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.ClearTimerCommandHandlerDep
):
    await handler.handle(ClearTimerCommand(user_id=uid, card_id=CardID(card_id)))


@cards_router.post(
    "/{card_id}/attachments",
    response_model=schemas.AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_attachment(
    card_id: uuid.UUID,
    file: UploadFile,
    uid: UIDDep,
    handler: providers.AddAttachmentCommandHandlerDep,
):
    result = await handler.handle(
        AddAttachmentCommand(
            user_id=uid,
            card_id=CardID(card_id),
            # Columns hold 255 characters; the end of a name carries the extension.
            filename=(file.filename or "file")[-255:],
            content_type=(file.content_type or "application/octet-stream")[:255],
            data=await file.read(MAX_ATTACHMENT_BYTES + 1),
        )
    )
    return schemas.AttachmentResponse.from_dto(result)


# A link in the body, not a redirect: following one cannot carry the bearer token.
@attachments_router.get(
    "/{attachment_id}/url", response_model=schemas.AttachmentUrlResponse
)
async def get_attachment_url(
    attachment_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.GetAttachmentUrlQueryHandlerDep,
):
    url = await handler.handle(
        GetAttachmentUrlQuery(user_id=uid, attachment_id=AttachmentID(attachment_id))
    )
    return schemas.AttachmentUrlResponse(url=url)


@attachments_router.delete("/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    attachment_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteAttachmentCommandHandlerDep,
):
    await handler.handle(
        DeleteAttachmentCommand(user_id=uid, attachment_id=AttachmentID(attachment_id))
    )


@cards_router.put("/{card_id}/watch", status_code=status.HTTP_204_NO_CONTENT)
async def watch_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.WatchCardCommandHandlerDep
):
    await handler.handle(
        WatchCardCommand(user_id=uid, card_id=CardID(card_id), watch=True)
    )


@cards_router.delete("/{card_id}/watch", status_code=status.HTTP_204_NO_CONTENT)
async def unwatch_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.WatchCardCommandHandlerDep
):
    await handler.handle(
        WatchCardCommand(user_id=uid, card_id=CardID(card_id), watch=False)
    )


# Names what changed and nothing else: the browser then asks for it as usual, which
# checks access again.
@events_router.get("", response_class=StreamingResponse)
async def listen(
    uid: UIDDep,
    container: ContainerDep,
    handler: providers.GetEventTopicsQueryHandlerDep,
    board_id: uuid.UUID | None = None,
):
    topics = await handler.handle(
        GetEventTopicsQuery(
            user_id=uid, board_id=BoardID(board_id) if board_id else None
        )
    )
    return StreamingResponse(
        container.events.stream(topics),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@cards_router.get("", response_model=list[schemas.FoundCardResponse])
async def search_cards(
    uid: UIDDep,
    handler: providers.SearchCardsQueryHandlerDep,
    search: Annotated[str, Query(max_length=255)] = "",
    my_open: bool = False,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    result = await handler.handle(
        SearchCardsQuery(user_id=uid, text=search, my_open=my_open, limit=limit)
    )
    return [schemas.FoundCardResponse.from_found(item) for item in result]


@boards_router.get("/{board_id}/archive", response_model=list[schemas.CardResponse])
async def list_archived_cards(
    board_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.ListArchivedCardsQueryHandlerDep,
):
    result = await handler.handle(
        ListArchivedCardsQuery(user_id=uid, board_id=BoardID(board_id))
    )
    return [schemas.CardResponse.from_dto(card) for card in result]


@cards_router.post("/{card_id}/archive", status_code=status.HTTP_204_NO_CONTENT)
async def archive_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.ArchiveCardCommandHandlerDep
):
    await handler.handle(
        ArchiveCardCommand(user_id=uid, card_id=CardID(card_id), archive=True)
    )


@cards_router.post("/{card_id}/restore", status_code=status.HTTP_204_NO_CONTENT)
async def restore_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.ArchiveCardCommandHandlerDep
):
    await handler.handle(
        ArchiveCardCommand(user_id=uid, card_id=CardID(card_id), archive=False)
    )


@boards_router.post(
    "/{board_id}/views",
    response_model=schemas.ViewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def save_view(
    board_id: uuid.UUID,
    body: schemas.SaveViewRequest,
    uid: UIDDep,
    handler: providers.SaveViewCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.ViewResponse.from_dto(result)


@views_router.delete("/{view_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_view(
    view_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteViewCommandHandlerDep
):
    await handler.handle(DeleteViewCommand(user_id=uid, view_id=ViewID(view_id)))


@boards_router.get("/{board_id}/plan", response_model=list[schemas.CardResponse])
async def list_cards_to_plan(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.ListCardsToPlanQueryHandlerDep
):
    result = await handler.handle(
        ListCardsToPlanQuery(user_id=uid, board_id=BoardID(board_id))
    )
    return [schemas.CardResponse.from_dto(card) for card in result]


@boards_router.get("/{board_id}/cards/{number}", response_model=schemas.CardResponse)
async def get_card_by_number(
    board_id: uuid.UUID,
    number: Annotated[int, Path(ge=1, le=2**31 - 1)],
    uid: UIDDep,
    handler: providers.GetCardByNumberQueryHandlerDep,
):
    result = await handler.handle(
        GetCardByNumberQuery(user_id=uid, board_id=BoardID(board_id), number=number)
    )
    return schemas.CardResponse.from_dto(result)


@cards_router.put("/{card_id}/plan", status_code=status.HTTP_204_NO_CONTENT)
async def plan_card(
    card_id: uuid.UUID,
    body: schemas.PlanCardRequest,
    uid: UIDDep,
    handler: providers.PlanCardCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, card_id))


@boards_router.post(
    "/{board_id}/sprints",
    response_model=schemas.SprintResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_sprint(
    board_id: uuid.UUID,
    body: schemas.CreateSprintRequest,
    uid: UIDDep,
    handler: providers.CreateSprintCommandHandlerDep,
):
    result = await handler.handle(
        CreateSprintCommand(user_id=uid, board_id=BoardID(board_id), name=body.name)
    )
    return schemas.SprintResponse.from_dto(result)


@sprints_router.put("/{sprint_id}", response_model=schemas.SprintResponse)
async def edit_sprint(
    sprint_id: uuid.UUID,
    body: schemas.EditSprintRequest,
    uid: UIDDep,
    handler: providers.EditSprintCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, sprint_id))
    return schemas.SprintResponse.from_dto(result)


@sprints_router.post("/{sprint_id}/start", status_code=status.HTTP_204_NO_CONTENT)
async def start_sprint(
    sprint_id: uuid.UUID, uid: UIDDep, handler: providers.StartSprintCommandHandlerDep
):
    await handler.handle(StartSprintCommand(user_id=uid, sprint_id=SprintID(sprint_id)))


@sprints_router.post("/{sprint_id}/complete", status_code=status.HTTP_204_NO_CONTENT)
async def complete_sprint(
    sprint_id: uuid.UUID,
    body: schemas.CompleteSprintRequest,
    uid: UIDDep,
    handler: providers.CompleteSprintCommandHandlerDep,
):
    await handler.handle(
        CompleteSprintCommand(
            user_id=uid,
            sprint_id=SprintID(sprint_id),
            move_open_to=SprintID(body.move_open_to) if body.move_open_to else None,
        )
    )


@sprints_router.delete("/{sprint_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sprint(
    sprint_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteSprintCommandHandlerDep
):
    await handler.handle(
        DeleteSprintCommand(user_id=uid, sprint_id=SprintID(sprint_id))
    )


@cards_router.post("/{card_id}/links", status_code=status.HTTP_204_NO_CONTENT)
async def link_cards(
    card_id: uuid.UUID,
    body: schemas.LinkCardsRequest,
    uid: UIDDep,
    handler: providers.LinkCardsCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, card_id))


@links_router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_cards(
    link_id: uuid.UUID, uid: UIDDep, handler: providers.UnlinkCardsCommandHandlerDep
):
    await handler.handle(UnlinkCardsCommand(user_id=uid, link_id=LinkID(link_id)))


@sprints_router.get("/{sprint_id}/burndown", response_model=schemas.BurndownResponse)
async def get_burndown(
    sprint_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.GetBurndownQueryHandlerDep,
    timezone: ZoneInfo,
):
    result = await handler.handle(
        GetBurndownQuery(user_id=uid, sprint_id=SprintID(sprint_id), timezone=timezone)
    )
    return schemas.BurndownResponse.from_dto(result)


@boards_router.get(
    "/{board_id}/velocity", response_model=list[schemas.SprintVelocityResponse]
)
async def get_velocity(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.GetVelocityQueryHandlerDep
):
    result = await handler.handle(
        GetVelocityQuery(user_id=uid, board_id=BoardID(board_id))
    )
    return [schemas.SprintVelocityResponse.from_dto(item) for item in result]


@boards_router.get(
    "/{board_id}/cycle-time", response_model=list[schemas.CardCycleResponse]
)
async def get_cycle_time(
    board_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.GetCycleTimeQueryHandlerDep,
    days: Annotated[int, Query(ge=1, le=366)] = 90,
):
    result = await handler.handle(
        GetCycleTimeQuery(user_id=uid, board_id=BoardID(board_id), days=days)
    )
    return [schemas.CardCycleResponse.from_dto(item) for item in result]


@boards_router.post(
    "/import",
    response_model=schemas.BoardResponse,
    status_code=status.HTTP_201_CREATED,
)
async def import_board(
    file: UploadFile,
    source: Annotated[ImportSource, Form()],
    uid: UIDDep,
    handler: providers.ImportBoardCommandHandlerDep,
    workspace_id: Annotated[uuid.UUID | None, Form()] = None,
    title: Annotated[schemas.Title | None, Form()] = None,
):
    result = await handler.handle(
        ImportBoardCommand(
            user_id=uid,
            workspace_id=WorkspaceID(workspace_id) if workspace_id else None,
            source=source,
            title=title,
            data=await file.read(MAX_IMPORT_BYTES + 1),
        )
    )
    return schemas.BoardResponse.from_dto(result)


@boards_router.get(
    "/{board_id}/integrations", response_model=schemas.IntegrationsResponse
)
async def get_integrations(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.GetIntegrationsQueryHandlerDep
):
    result = await handler.handle(
        GetIntegrationsQuery(user_id=uid, board_id=BoardID(board_id))
    )
    return schemas.IntegrationsResponse.from_dto(result)


@boards_router.post(
    "/{board_id}/automations",
    response_model=schemas.AutomationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_automation(
    board_id: uuid.UUID,
    body: schemas.AutomationRequest,
    uid: UIDDep,
    handler: providers.AddAutomationCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.AutomationResponse.from_dto(result)


@automations_router.delete("/{automation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_automation(
    automation_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteAutomationCommandHandlerDep,
):
    await handler.handle(
        DeleteAutomationCommand(user_id=uid, automation_id=AutomationID(automation_id))
    )


@boards_router.post(
    "/{board_id}/webhooks",
    response_model=schemas.WebhookResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_webhook(
    board_id: uuid.UUID,
    body: schemas.WebhookRequest,
    uid: UIDDep,
    handler: providers.AddWebhookCommandHandlerDep,
):
    result = await handler.handle(body.to_dto(uid, board_id))
    return schemas.WebhookResponse.from_dto(result)


@webhooks_router.delete("/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(
    webhook_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DeleteWebhookCommandHandlerDep,
):
    await handler.handle(
        DeleteWebhookCommand(user_id=uid, webhook_id=WebhookID(webhook_id))
    )


@boards_router.put(
    "/{board_id}/github", response_model=schemas.GitHubConnectionResponse
)
async def connect_github(
    board_id: uuid.UUID, uid: UIDDep, handler: providers.ConnectGitHubCommandHandlerDep
):
    result = await handler.handle(
        ConnectGitHubCommand(user_id=uid, board_id=BoardID(board_id))
    )
    return schemas.GitHubConnectionResponse.from_dto(result)


@boards_router.delete("/{board_id}/github", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_github(
    board_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.DisconnectGitHubCommandHandlerDep,
):
    await handler.handle(
        DisconnectGitHubCommand(user_id=uid, board_id=BoardID(board_id))
    )


MAX_EVENT_BYTES = 5 * 1024 * 1024


# Anybody can call this; the signature tells GitHub from others.
@github_router.post("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def receive_github_event(
    connection_id: uuid.UUID,
    request: Request,
    handler: providers.ReceiveGitHubEventCommandHandlerDep,
    x_github_event: Annotated[str, Header()] = "",
    x_hub_signature_256: Annotated[str, Header()] = "",
):
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_EVENT_BYTES:
            raise ImportTooLarge({"max_bytes": MAX_EVENT_BYTES})
    await handler.handle(
        ReceiveGitHubEventCommand(
            connection_id=GitHubConnectionID(connection_id),
            event=x_github_event,
            signature=x_hub_signature_256,
            body=bytes(body),
        )
    )
