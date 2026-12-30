import pytest

from boards.application import commands as c
from boards.application.exceptions import UnsupportedBackground
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.set_background_image import (
    MAX_BACKGROUND_BYTES,
    SetBackgroundImageCommandHandler,
)
from shared.application.exceptions import Conflict
from tests import factories as f


@pytest.fixture
def board(boards_uow):
    board = f.make_board()
    boards_uow.boards.seed(board)
    return board


async def _set(boards_uow, storage, board, data=b"image", content_type="image/png"):
    image = c.UploadedImage(data, content_type) if data else None
    return await SetBackgroundImageCommandHandler(boards_uow, storage).handle(
        c.SetBackgroundImageCommand(f.USER_ID, board.id, image)
    )


async def test_a_new_image_replaces_the_old_file(boards_uow, storage, board):
    first = await _set(boards_uow, storage, board)
    second = await _set(boards_uow, storage, board, b"other", "image/webp")

    assert first.background_image != second.background_image
    assert list(storage.objects) == [second.background_image]

    assert (await _set(boards_uow, storage, board, None)).background_image is None
    assert storage.objects == {}


@pytest.mark.parametrize(
    ("data", "content_type"),
    [(b"<svg/>", "image/svg+xml"), (b"x" * (MAX_BACKGROUND_BYTES + 1), "image/png")],
)
async def test_other_files_are_refused(boards_uow, storage, board, data, content_type):
    with pytest.raises(UnsupportedBackground):
        await _set(boards_uow, storage, board, data, content_type)

    assert storage.objects == {}


async def test_a_failed_save_keeps_the_old_image_only(
    boards_uow, storage, board, monkeypatch
):
    before = await _set(boards_uow, storage, board)

    async def fail():
        raise Conflict

    monkeypatch.setattr(boards_uow, "commit", fail)
    with pytest.raises(Conflict):
        await _set(boards_uow, storage, board, b"other")

    assert list(storage.objects) == [before.background_image]


async def test_the_image_goes_with_the_board(boards_uow, storage, board):
    await _set(boards_uow, storage, board)

    await DeleteBoardCommandHandler(boards_uow, storage).handle(
        c.DeleteBoardCommand(f.USER_ID, board.id)
    )

    assert storage.objects == {}
