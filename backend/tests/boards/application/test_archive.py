import pytest

from boards.application import commands as c
from boards.application.exceptions import BoardIsReadOnly, CardArchived, ViewNotFound
from boards.application.handlers.archive_card import ArchiveCardCommandHandler
from boards.application.handlers.delete_view import DeleteViewCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_board import GetBoardQueryHandler
from boards.application.handlers.list_archived_cards import (
    ListArchivedCardsQueryHandler,
)
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.save_view import SaveViewCommandHandler
from boards.application.queries import GetBoardQuery, ListArchivedCardsQuery
from boards.domain.entities import CardFilter
from boards.domain.enums import ActivityKind, BoardRole, CardType
from tests import factories as f

OWNER, VIEWER, STRANGER = f.USER_ID, f.OTHER_USER_ID, f.STRANGER_ID


@pytest.fixture
def board(boards_uow, uow):
    board = f.make_board(members={VIEWER: BoardRole.VIEWER})
    boards_uow.boards.seed(board)
    uow.users.seed(f.make_user())
    return board


@pytest.fixture
def cards(boards_uow, board):
    todo = f.make_list()
    cards = [f.make_card(list_id=todo.id, position=i, number=i + 1) for i in range(3)]
    boards_uow.lists.seed(todo)
    boards_uow.cards.seed(*cards)
    return cards


async def _archive(boards_uow, card, archive=True, user=OWNER):
    await ArchiveCardCommandHandler(boards_uow).handle(
        c.ArchiveCardCommand(user, card.id, archive)
    )


async def test_archived_card_leaves_the_board_and_comes_back_last(
    boards_uow, uow, board, cards
):
    async def on_board():
        detail = await GetBoardQueryHandler(boards_uow, uow).handle(
            GetBoardQuery(OWNER, board.id)
        )
        return [card.number for card in detail.lists[0].cards]

    await _archive(boards_uow, cards[0])
    await _archive(boards_uow, cards[0])  # changes nothing
    assert await on_board() == [2, 3]
    archived = await ListArchivedCardsQueryHandler(boards_uow).handle(
        ListArchivedCardsQuery(VIEWER, board.id)
    )
    assert [card.number for card in archived] == [1]

    await _archive(boards_uow, cards[0], archive=False)
    assert await on_board() == [2, 3, 1]
    kinds = [item.kind for item in boards_uow.activities.recorded]
    assert kinds == [ActivityKind.ARCHIVED, ActivityKind.RESTORED]


async def test_archived_card_does_not_change(boards_uow, cards):
    card = cards[0]
    await _archive(boards_uow, card)

    with pytest.raises(CardArchived):
        await MoveCardCommandHandler(boards_uow).handle(
            c.MoveCardCommand(OWNER, card.id, card.list_id, 0)
        )
    with pytest.raises(CardArchived):
        await EditCardCommandHandler(boards_uow).handle(
            c.EditCardCommand(OWNER, card.id, card.version, card.fields)
        )


async def test_views_are_for_the_board_and_editors_change_them(boards_uow, uow, board):
    save = SaveViewCommandHandler(boards_uow)
    bugs = CardFilter(types=(CardType.BUG,))
    with pytest.raises(BoardIsReadOnly):
        await save.handle(c.SaveViewCommand(VIEWER, board.id, "Bugs", bugs))
    view = await save.handle(c.SaveViewCommand(OWNER, board.id, "Bugs", bugs))

    detail = await GetBoardQueryHandler(boards_uow, uow).handle(
        GetBoardQuery(OWNER, board.id)
    )
    assert detail.views == [view]

    delete = DeleteViewCommandHandler(boards_uow)
    with pytest.raises(ViewNotFound):
        await delete.handle(c.DeleteViewCommand(STRANGER, view.id))
    await delete.handle(c.DeleteViewCommand(OWNER, view.id))
    assert await boards_uow.views.list_by_board(board.id) == []
