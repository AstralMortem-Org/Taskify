import pytest

from tests import factories as f
from users.application.commands import UploadAvatarCommand
from users.application.exceptions import AvatarNotFound, UnsupportedAvatar
from users.application.handlers.get_avatar_url import GetAvatarUrlQueryHandler
from users.application.handlers.upload_avatar import (
    MAX_AVATAR_BYTES,
    UploadAvatarCommandHandler,
)
from users.application.queries import GetAvatarUrlQuery


@pytest.fixture
def handler(uow, storage) -> UploadAvatarCommandHandler:
    return UploadAvatarCommandHandler(uow, storage)


async def test_upload_replaces_the_previous_avatar(handler, uow, storage):
    storage.objects["avatars/old.png"] = b"old"
    uow.users.seed(f.make_user(avatar="avatars/old.png"))

    result = await handler.handle(UploadAvatarCommand(f.USER_ID, b"new", "image/png"))

    assert storage.objects == {result.avatar: b"new"}
    assert result.avatar.endswith(".png")
    assert uow.commits == 1


async def test_failing_cleanup_does_not_fail_the_upload(
    handler, uow, storage, monkeypatch
):
    async def broken_delete(key):
        raise OSError

    monkeypatch.setattr(storage, "delete", broken_delete)
    uow.users.seed(f.make_user(avatar="avatars/old.png"))

    result = await handler.handle(UploadAvatarCommand(f.USER_ID, b"new", "image/png"))

    assert result.avatar != "avatars/old.png"


@pytest.mark.parametrize(
    ("data", "content_type"),
    [
        pytest.param(b"<svg/>", "image/svg+xml", id="scriptable-type"),
        pytest.param(b"x" * (MAX_AVATAR_BYTES + 1), "image/png", id="too-big"),
    ],
)
async def test_unsupported_file_is_never_stored(
    handler, uow, storage, data, content_type
):
    uow.users.seed(f.make_user())

    with pytest.raises(UnsupportedAvatar):
        await handler.handle(UploadAvatarCommand(f.USER_ID, data, content_type))

    assert storage.objects == {}


async def test_avatar_url_needs_an_avatar(uow, storage):
    uow.users.seed(f.make_user(avatar=None))

    with pytest.raises(AvatarNotFound):
        await GetAvatarUrlQueryHandler(uow, storage).handle(
            GetAvatarUrlQuery(f.USER_ID)
        )
