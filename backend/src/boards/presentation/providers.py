from typing import Annotated

from fastapi import Depends

from boards.application.handlers.add_member import AddMemberCommandHandler
from boards.application.handlers.create_board import CreateBoardCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.create_list import CreateListCommandHandler
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.delete_list import DeleteListCommandHandler
from boards.application.handlers.edit_board import EditBoardCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_board import GetBoardQueryHandler
from boards.application.handlers.get_public_board import GetPublicBoardQueryHandler
from boards.application.handlers.list_boards import ListBoardsQueryHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.move_list import MoveListCommandHandler
from boards.application.handlers.remove_member import RemoveMemberCommandHandler
from boards.application.handlers.rename_list import RenameListCommandHandler
from boards.application.handlers.set_board_visibility import (
    SetBoardVisibilityCommandHandler,
)
from boards.application.ports.uow import IBoardUnitOfWork
from boards.infrastructure.uow import SABoardUnitOfWork
from shared.presentation.http.wiring import ContainerDep
from users.presentation.providers import UOWDep as UsersUOWDep

# ============ ADAPTERS ======================================


async def get_uow(container: ContainerDep):
    return SABoardUnitOfWork(container.session_maker)


UOWDep = Annotated[IBoardUnitOfWork, Depends(get_uow)]

# ============ HANDLERS ======================================


async def create_board_command_handler(uow: UOWDep):
    return CreateBoardCommandHandler(uow)


CreateBoardCommandHandlerDep = Annotated[
    CreateBoardCommandHandler, Depends(create_board_command_handler)
]


async def edit_board_command_handler(uow: UOWDep):
    return EditBoardCommandHandler(uow)


EditBoardCommandHandlerDep = Annotated[
    EditBoardCommandHandler, Depends(edit_board_command_handler)
]


async def delete_board_command_handler(uow: UOWDep):
    return DeleteBoardCommandHandler(uow)


DeleteBoardCommandHandlerDep = Annotated[
    DeleteBoardCommandHandler, Depends(delete_board_command_handler)
]


async def set_board_visibility_command_handler(uow: UOWDep):
    return SetBoardVisibilityCommandHandler(uow)


SetBoardVisibilityCommandHandlerDep = Annotated[
    SetBoardVisibilityCommandHandler, Depends(set_board_visibility_command_handler)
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


async def rename_list_command_handler(uow: UOWDep):
    return RenameListCommandHandler(uow)


RenameListCommandHandlerDep = Annotated[
    RenameListCommandHandler, Depends(rename_list_command_handler)
]


async def move_list_command_handler(uow: UOWDep):
    return MoveListCommandHandler(uow)


MoveListCommandHandlerDep = Annotated[
    MoveListCommandHandler, Depends(move_list_command_handler)
]


async def delete_list_command_handler(uow: UOWDep):
    return DeleteListCommandHandler(uow)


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


async def delete_card_command_handler(uow: UOWDep):
    return DeleteCardCommandHandler(uow)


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
