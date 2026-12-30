import uuid

from fastapi import APIRouter, status

from boards.application.commands import (
    AddMemberCommand,
    DeleteBoardCommand,
    DeleteCardCommand,
    DeleteListCommand,
    RemoveMemberCommand,
)
from boards.application.queries import (
    GetBoardQuery,
    GetPublicBoardQuery,
    ListBoardsQuery,
)
from boards.domain.ids import BoardID, CardID, ListID
from boards.presentation import providers, schemas
from users.domain.ids import UserID
from users.presentation.security import UIDDep

boards_router = APIRouter(prefix="/boards", tags=["Boards"])
lists_router = APIRouter(prefix="/lists", tags=["Lists"])
cards_router = APIRouter(prefix="/cards", tags=["Cards"])


@boards_router.get("", response_model=schemas.BoardsResponse)
async def list_boards(uid: UIDDep, handler: providers.ListBoardsQueryHandlerDep):
    result = await handler.handle(ListBoardsQuery(user_id=uid))
    return schemas.BoardsResponse.from_dto(result)


@boards_router.post(
    "", response_model=schemas.BoardResponse, status_code=status.HTTP_201_CREATED
)
async def create_board(
    body: schemas.BoardRequest,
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


@boards_router.put(
    "/{board_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def add_member(
    board_id: uuid.UUID,
    member_id: uuid.UUID,
    uid: UIDDep,
    handler: providers.AddMemberCommandHandlerDep,
):
    await handler.handle(
        AddMemberCommand(
            user_id=uid, board_id=BoardID(board_id), member_id=UserID(member_id)
        )
    )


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
async def rename_list(
    list_id: uuid.UUID,
    body: schemas.ListRequest,
    uid: UIDDep,
    handler: providers.RenameListCommandHandlerDep,
):
    await handler.handle(body.to_rename_dto(uid, list_id))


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


@cards_router.post("/{card_id}/move", status_code=status.HTTP_204_NO_CONTENT)
async def move_card(
    card_id: uuid.UUID,
    body: schemas.MoveCardRequest,
    uid: UIDDep,
    handler: providers.MoveCardCommandHandlerDep,
):
    await handler.handle(body.to_dto(uid, card_id))


@cards_router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card(
    card_id: uuid.UUID, uid: UIDDep, handler: providers.DeleteCardCommandHandlerDep
):
    await handler.handle(DeleteCardCommand(user_id=uid, card_id=CardID(card_id)))
