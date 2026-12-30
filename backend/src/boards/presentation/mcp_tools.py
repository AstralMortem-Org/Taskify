"""What AI assistants can do: the same handlers as the API, with answers kept short."""

import uuid
from collections.abc import Awaitable, Callable, Mapping
from datetime import date
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from fastmcp.server.auth import require_scopes
from pydantic import Field, NaiveDatetime

from boards.application.commands import (
    AddChecklistItemCommand,
    MoveCardCommand,
)
from boards.application.queries import (
    BoardDetailResultDTO,
    CardDetailResultDTO,
    CardResultDTO,
    GetBoardQuery,
    GetCardByNumberQuery,
    GetCardQuery,
    ListBoardsQuery,
    ListCardsToPlanQuery,
    SearchCardsQuery,
)
from boards.domain.enums import CardPriority, CardType
from boards.domain.ids import BoardID, CardID, ListID
from boards.presentation import providers, schemas
from shared.infrastructure.celery.di import inject_fastapi
from shared.presentation.mcp import with_readable_errors
from users.domain.ids import UserID
from users.presentation.mcp_auth import WRITE_SCOPE, current_user_id

Clearable = Literal["assignee", "start_date", "due_date", "estimate", "parent"]
_CLEARS = {"assignee": "assigned_to_id", "parent": "parent_id"}


def _provide(dependency: Any) -> Callable[[], Awaitable[Any]]:
    """Builds a handler as FastAPI does for the endpoints."""

    @inject_fastapi
    async def provide(handler: dependency):
        return handler

    return provide


_list_boards = _provide(providers.ListBoardsQueryHandlerDep)
_get_board = _provide(providers.GetBoardQueryHandlerDep)
_get_card = _provide(providers.GetCardQueryHandlerDep)
_get_card_by_number = _provide(providers.GetCardByNumberQueryHandlerDep)
_list_cards_to_plan = _provide(providers.ListCardsToPlanQueryHandlerDep)
_search_cards = _provide(providers.SearchCardsQueryHandlerDep)
_create_card = _provide(providers.CreateCardCommandHandlerDep)
_edit_card = _provide(providers.EditCardCommandHandlerDep)
_move_card = _provide(providers.MoveCardCommandHandlerDep)
_add_comment = _provide(providers.AddCommentCommandHandlerDep)
_add_checklist_item = _provide(providers.AddChecklistItemCommandHandlerDep)


def _brief(card: CardResultDTO, board_key: str | None = None) -> dict[str, Any]:
    """Only what is set: an assistant pays for every word it reads."""
    brief = {
        "id": str(card.id),
        "key": f"{board_key}-{card.number}" if board_key else None,
        "number": card.number,
        "title": card.title,
        "type": card.type,
        "priority": card.priority,
        "is_completed": card.is_completed,
        "is_archived": card.is_archived or None,
        "assigned_to_id": str(card.assigned_to_id) if card.assigned_to_id else None,
        "label_ids": [str(id) for id in card.label_ids] or None,
        "start_date": card.start_date and card.start_date.isoformat(),
        "due_date": card.due_date and card.due_date.isoformat(),
        "estimate": card.estimate,
        "parent_id": str(card.parent_id) if card.parent_id else None,
        "sprint_id": str(card.sprint_id) if card.sprint_id else None,
    }
    return {name: value for name, value in brief.items() if value is not None}


async def _load_board(user_id: UserID, board_id: uuid.UUID) -> BoardDetailResultDTO:
    return await (await _get_board()).handle(GetBoardQuery(user_id, BoardID(board_id)))


async def list_boards() -> list[dict[str, Any]]:
    """The boards you can open, with your right on each: view, edit or manage."""
    listed = await (await _list_boards()).handle(ListBoardsQuery(current_user_id()))
    return [
        {
            "id": str(item.board.id),
            "key": item.board.key,
            "title": item.board.title,
            "description": item.board.description,
            "right": item.right.name.lower(),
        }
        for item in listed
    ]


async def get_board(
    board_id: uuid.UUID,
    cards_per_column: Annotated[int, Field(ge=0, le=500)] = 50,
) -> dict[str, Any]:
    """Columns with their cards, people, labels, sprints and epics of a board.

    Cards of the backlog and of sprints that have not started are in list_plan.
    """
    found = await _load_board(current_user_id(), board_id)
    return {
        "id": str(found.board.id),
        "key": found.board.key,
        "title": found.board.title,
        "description": found.board.description,
        "right": found.right.name.lower(),
        "columns": [
            {
                "id": str(item.id),
                "title": item.title,
                "stage": item.category,
                "card_limit": item.card_limit,
                "cards_total": len(item.cards),
                "cards": [_brief(card) for card in item.cards[:cards_per_column]],
            }
            for item in found.lists
        ],
        "people": [
            {
                "id": str(item.person.id),
                "username": item.person.username,
                "full_name": item.person.full_name,
            }
            for item in found.people
        ],
        "labels": [{"id": str(item.id), "name": item.name} for item in found.labels],
        "sprints": [
            {
                "id": str(item.id),
                "name": item.name,
                "goal": item.goal,
                "status": item.status,
                "end_date": item.end_date and item.end_date.isoformat(),
            }
            for item in found.sprints
        ],
        "epics": [
            {"id": str(item.id), "number": item.number, "title": item.title}
            for item in found.epics
        ],
    }


async def list_plan(
    board_id: uuid.UUID,
    offset: Annotated[int, Field(ge=0)] = 0,
    limit: Annotated[int, Field(ge=1, le=500)] = 100,
) -> dict[str, Any]:
    """The cards of a board, also those in the backlog and in future sprints."""
    cards = await (await _list_cards_to_plan()).handle(
        ListCardsToPlanQuery(current_user_id(), BoardID(board_id))
    )
    return {
        "total": len(cards),
        "cards": [
            _brief(card) | {"in_backlog": card.in_backlog}
            for card in cards[offset : offset + limit]
        ],
    }


async def _search(text: str, my_open: bool, limit: int) -> list[dict[str, Any]]:
    found = await (await _search_cards()).handle(
        SearchCardsQuery(current_user_id(), text=text, my_open=my_open, limit=limit)
    )
    return [
        _brief(item.card, item.board_key)
        | {
            "board_id": str(item.board_id),
            "board": item.board_title,
            "column": item.list_title,
        }
        for item in found
    ]


async def search_cards(
    text: Annotated[str, Field(min_length=1, max_length=255)],
    limit: Annotated[int, Field(ge=1, le=50)] = 20,
) -> list[dict[str, Any]]:
    """Finds cards on all boards by their text, or by a key such as ROAD-42."""
    return await _search(text, my_open=False, limit=limit)


async def my_cards(
    limit: Annotated[int, Field(ge=1, le=100)] = 50,
) -> list[dict[str, Any]]:
    """Open cards assigned to you, on all boards."""
    return await _search("", my_open=True, limit=limit)


async def get_card(board_id: uuid.UUID, number: int) -> dict[str, Any]:
    """Everything about one card. The number is the 42 of ROAD-42."""
    user_id = current_user_id()
    card = await (await _get_card_by_number()).handle(
        GetCardByNumberQuery(user_id, BoardID(board_id), number)
    )
    found: CardDetailResultDTO = await (await _get_card()).handle(
        GetCardQuery(user_id, card.id)
    )
    names: Mapping[Any, str] = {person.id: person.username for person in found.people}
    return _brief(found.card) | {
        "column_id": str(found.card.list_id),
        "in_backlog": found.card.in_backlog,
        "description": found.card.description,
        "checklist": [
            {"title": item.title, "is_done": item.is_done} for item in found.checklist
        ],
        "comments": [
            {
                "author": names.get(item.author_id),
                "at": item.created_at.isoformat(),
                "body": item.body,
            }
            for item in found.comments
        ],
        "files": [item.filename for item in found.attachments],
        "subtasks": [
            {
                "number": item.number,
                "title": item.title,
                "is_completed": item.is_completed,
            }
            for item in found.children
        ],
        "links": [
            {
                "kind": item.kind,
                "this_card_is": "source" if item.is_source else "target",
                "number": item.card.number,
                "title": item.card.title,
            }
            for item in found.links
        ],
        "development": [
            {"title": item.title, "url": item.url, "state": item.state}
            for item in found.development
        ],
    }


async def create_card(
    column_id: uuid.UUID,
    title: str,
    description: str = "",
    type: CardType = CardType.TASK,
    parent_id: uuid.UUID | None = None,
    sprint_id: uuid.UUID | None = None,
    in_backlog: bool = False,
) -> dict[str, Any]:
    """Adds a card to a column. Without a sprint or backlog it shows on the board.

    An epic can be the parent of tasks, stories and bugs, and those of subtasks.
    Set the rest, such as the assignee, with update_card.
    """
    body = schemas.CreateCardRequest(
        title=title,
        description=description,
        type=type,
        parent_id=parent_id,
        sprint_id=sprint_id,
        in_backlog=in_backlog,
    )
    return _brief(
        await (await _create_card()).handle(body.to_dto(current_user_id(), column_id))
    )


async def update_card(
    card_id: uuid.UUID,
    title: str | None = None,
    description: str | None = None,
    priority: CardPriority | None = None,
    assigned_to_id: uuid.UUID | None = None,
    label_ids: list[uuid.UUID] | None = None,
    start_date: date | None = None,
    due_date: NaiveDatetime | None = None,
    estimate: int | None = None,
    parent_id: uuid.UUID | None = None,
    is_completed: bool | None = None,
    clear: list[Clearable] | None = None,
) -> dict[str, Any]:
    """Changes the given fields of a card and leaves the others.

    label_ids replaces all labels. due_date has no time zone. Name fields in clear to
    empty them.
    """
    user_id = current_user_id()
    now: CardResultDTO = (
        await (await _get_card()).handle(GetCardQuery(user_id, CardID(card_id)))
    ).card
    state: dict[str, Any] = {
        "version": now.version,
        "title": now.title,
        "description": now.description,
        "type": now.type,
        "priority": now.priority,
        "assigned_to_id": now.assigned_to_id and now.assigned_to_id.value,
        "label_ids": [id.value for id in now.label_ids],
        "start_date": now.start_date,
        "due_date": now.due_date,
        "estimate": now.estimate,
        "parent_id": now.parent_id and now.parent_id.value,
        "is_completed": now.is_completed,
    }
    given = {
        "title": title,
        "description": description,
        "priority": priority,
        "assigned_to_id": assigned_to_id,
        "label_ids": label_ids,
        "start_date": start_date,
        "due_date": due_date,
        "estimate": estimate,
        "parent_id": parent_id,
        "is_completed": is_completed,
    }
    state |= {name: value for name, value in given.items() if value is not None}
    state |= {_CLEARS.get(name, name): None for name in clear or ()}
    body = schemas.EditCardRequest(**state)
    return _brief(await (await _edit_card()).handle(body.to_dto(user_id, card_id)))


async def move_card(
    card_id: uuid.UUID,
    column_id: uuid.UUID,
    position: Annotated[int, Field(ge=0)] = 0,
) -> dict[str, Any]:
    """Moves a card to a column, to the top unless given a position.

    A column whose stage is done completes the card.
    """
    return _brief(
        await (await _move_card()).handle(
            MoveCardCommand(
                current_user_id(), CardID(card_id), ListID(column_id), position
            )
        )
    )


async def add_comment(card_id: uuid.UUID, body: str) -> dict[str, Any]:
    """Comments on a card in your name. @username notifies that person."""
    request = schemas.CommentRequest(body=body)
    made = await (await _add_comment()).handle(
        request.to_create_dto(current_user_id(), card_id)
    )
    return {"id": str(made.id)}


async def add_checklist_item(
    card_id: uuid.UUID, title: schemas.Title
) -> dict[str, Any]:
    """Adds an item to the end of the checklist of a card."""
    made = await (await _add_checklist_item()).handle(
        AddChecklistItemCommand(current_user_id(), CardID(card_id), title)
    )
    return {"id": str(made.id)}


_READ: tuple[Callable[..., Any], ...] = (
    list_boards,
    get_board,
    list_plan,
    search_cards,
    my_cards,
    get_card,
)
_WRITE: tuple[Callable[..., Any], ...] = (
    create_card,
    update_card,
    move_card,
    add_comment,
    add_checklist_item,
)


def register_board_tools(mcp: FastMCP) -> None:
    for tool in _READ:
        mcp.tool(
            with_readable_errors(tool),
            annotations={"readOnlyHint": True, "openWorldHint": False},
        )
    for tool in _WRITE:
        mcp.tool(
            with_readable_errors(tool),
            annotations={
                "readOnlyHint": False,
                "destructiveHint": tool is update_card,
                "openWorldHint": False,
            },
            auth=require_scopes(WRITE_SCOPE),  # others do not even see it
        )
