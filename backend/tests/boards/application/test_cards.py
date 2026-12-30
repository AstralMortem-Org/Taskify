"""Rich cards: numbers, concurrent edits, labels, comments, files, history."""

from dataclasses import replace

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    AttachmentTooLarge,
    BoardOwnerRequired,
    CardChanged,
    CommentAuthorRequired,
    LabelNotOnBoard,
)
from boards.application.handlers.add_attachment import (
    MAX_ATTACHMENT_BYTES,
    AddAttachmentCommandHandler,
)
from boards.application.handlers.add_checklist_item import (
    AddChecklistItemCommandHandler,
)
from boards.application.handlers.add_comment import AddCommentCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.create_label import CreateLabelCommandHandler
from boards.application.handlers.delete_attachment import (
    DeleteAttachmentCommandHandler,
)
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.delete_checklist_item import (
    DeleteChecklistItemCommandHandler,
)
from boards.application.handlers.delete_comment import DeleteCommentCommandHandler
from boards.application.handlers.delete_label import DeleteLabelCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.edit_checklist_item import (
    EditChecklistItemCommandHandler,
)
from boards.application.handlers.edit_comment import EditCommentCommandHandler
from boards.application.handlers.edit_label import EditLabelCommandHandler
from boards.application.handlers.get_attachment_url import GetAttachmentUrlQueryHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.queries import GetAttachmentUrlQuery, GetCardQuery
from boards.domain.enums import ActivityKind, CardPriority
from boards.domain.ids import BoardID
from shared.application.exceptions import Conflict
from tests import factories as f

OWNER = f.USER_ID
MEMBER = f.OTHER_USER_ID


@pytest.fixture
def todo(boards_uow):
    todo = f.make_list(title="Todo")
    boards_uow.boards.seed(f.make_board(member_ids={MEMBER}))
    boards_uow.lists.seed(todo)
    return todo


@pytest.fixture
def card(boards_uow, todo):
    card = f.make_card(list_id=todo.id, title="Ship")
    boards_uow.cards.seed(card)
    return card


def _edit(card, user=OWNER, **changes):
    fields = replace(card.fields, **changes)
    return c.EditCardCommand(user, card.id, card.version, fields)


async def _attach(boards_uow, storage, card, data=b"hello", user=OWNER):
    return await AddAttachmentCommandHandler(boards_uow, storage).handle(
        c.AddAttachmentCommand(user, card.id, "../plan.txt", "text/plain", data)
    )


async def test_a_deleted_number_is_not_used_again(boards_uow, storage, todo):
    create = CreateCardCommandHandler(boards_uow)
    first = await create.handle(c.CreateCardCommand(OWNER, todo.id, "A", ""))
    await DeleteCardCommandHandler(boards_uow, storage).handle(
        c.DeleteCardCommand(OWNER, first.id)
    )
    second = await create.handle(c.CreateCardCommand(OWNER, todo.id, "B", ""))

    assert (first.number, second.number) == (1, 2)


async def test_saving_an_outdated_copy_is_refused(boards_uow, card):
    handler = EditCardCommandHandler(boards_uow)
    mine, theirs = _edit(card, title="Mine"), _edit(card, MEMBER, title="Theirs")
    await handler.handle(theirs)

    with pytest.raises(CardChanged):
        await handler.handle(mine)

    assert (await boards_uow.cards.get(card.id)).title == "Theirs"


async def test_one_save_records_every_change_once(boards_uow, card):
    label = f.make_label(name="Backend")
    boards_uow.labels.seed(label)

    await EditCardCommandHandler(boards_uow).handle(
        _edit(
            card,
            title="Ship it",
            description="Long text",
            priority=CardPriority.HIGH,
            assigned_to_id=MEMBER,
            label_ids=frozenset({label.id}),
        )
    )

    (activity,) = boards_uow.activities.recorded
    assert activity.kind is ActivityKind.EDITED
    assert activity.data["changes"] == [
        {"field": "title", "from": "Ship", "to": "Ship it"},
        {"field": "description"},
        {"field": "priority", "from": "medium", "to": "high"},
        {"field": "assigned_to_id", "from": None, "to": str(MEMBER)},
        {"field": "label_ids", "from": [], "to": ["Backend"]},
    ]


async def test_saving_without_changes_leaves_no_trace(boards_uow, card):
    result = await EditCardCommandHandler(boards_uow).handle(_edit(card))

    assert result.version == card.version
    assert boards_uow.activities.recorded == []


async def test_label_of_another_board_is_refused(boards_uow, card):
    foreign = f.make_label(board_id=BoardID())
    boards_uow.labels.seed(foreign)

    with pytest.raises(LabelNotOnBoard):
        await EditCardCommandHandler(boards_uow).handle(
            _edit(card, label_ids=frozenset({foreign.id}))
        )


async def test_only_a_change_of_list_is_recorded_as_a_move(boards_uow, todo, card):
    done = f.make_list(title="Done", position=1)
    boards_uow.lists.seed(done)
    handler = MoveCardCommandHandler(boards_uow)

    await handler.handle(c.MoveCardCommand(OWNER, card.id, todo.id, 0))
    await handler.handle(c.MoveCardCommand(OWNER, card.id, done.id, 0))

    (activity,) = boards_uow.activities.recorded
    assert (activity.data["from"], activity.data["to"]) == ("Todo", "Done")


async def test_labels_are_created_edited_and_deleted_by_the_owner(boards_uow, todo):
    label = await CreateLabelCommandHandler(boards_uow).handle(
        c.CreateLabelCommand(MEMBER, todo.board_id, "Bug", "#ff0000")
    )
    renamed = await EditLabelCommandHandler(boards_uow).handle(
        c.EditLabelCommand(MEMBER, label.id, "Defect", "#00ff00")
    )
    assert (renamed.name, renamed.color) == ("Defect", "#00ff00")

    delete = DeleteLabelCommandHandler(boards_uow)
    with pytest.raises(BoardOwnerRequired):
        await delete.handle(c.DeleteLabelCommand(MEMBER, label.id))
    await delete.handle(c.DeleteLabelCommand(OWNER, label.id))
    assert await boards_uow.labels.get(label.id) is None


async def test_checklist_item_lifecycle(boards_uow, uow, card):
    add = AddChecklistItemCommandHandler(boards_uow)
    first = await add.handle(c.AddChecklistItemCommand(MEMBER, card.id, "One"))
    second = await add.handle(c.AddChecklistItemCommand(MEMBER, card.id, "Two"))
    await EditChecklistItemCommandHandler(boards_uow).handle(
        c.EditChecklistItemCommand(MEMBER, second.id, "Two!", True)
    )

    query = GetCardQuery(MEMBER, card.id)
    detail = await GetCardQueryHandler(boards_uow, uow).handle(query)
    assert [(i.title, i.is_done) for i in detail.checklist] == [
        ("One", False),
        ("Two!", True),
    ]
    assert detail.card.counts is not None
    assert detail.card.counts.checklist_total == 2
    assert detail.card.counts.checklist_done == 1

    await DeleteChecklistItemCommandHandler(boards_uow).handle(
        c.DeleteChecklistItemCommand(MEMBER, first.id)
    )
    assert await boards_uow.checklist.get(first.id) is None


async def test_only_the_author_edits_a_comment(boards_uow, uow, card):
    comment = await AddCommentCommandHandler(boards_uow, uow).handle(
        c.AddCommentCommand(MEMBER, card.id, "First")
    )
    edit = EditCommentCommandHandler(boards_uow)

    with pytest.raises(CommentAuthorRequired):
        await edit.handle(c.EditCommentCommand(OWNER, comment.id, "Changed"))

    edited = await edit.handle(c.EditCommentCommand(MEMBER, comment.id, "Changed"))
    assert edited.body == "Changed"
    assert edited.edited_at is not None


async def test_comments_are_deleted_by_author_or_owner(boards_uow, uow, card):
    add = AddCommentCommandHandler(boards_uow, uow)
    delete = DeleteCommentCommandHandler(boards_uow)
    by_owner = await add.handle(c.AddCommentCommand(OWNER, card.id, "a"))
    by_member = await add.handle(c.AddCommentCommand(MEMBER, card.id, "b"))

    with pytest.raises(BoardOwnerRequired):
        await delete.handle(c.DeleteCommentCommand(MEMBER, by_owner.id))
    await delete.handle(c.DeleteCommentCommand(OWNER, by_member.id))

    assert [row.id for row in await boards_uow.comments.list_by_card(card.id)] == [
        by_owner.id
    ]


async def test_card_shows_people_who_have_left_the_board(boards_uow, uow, card):
    uow.users.seed(f.make_user(id=MEMBER, email="m@example.com", username="m"))
    await AddCommentCommandHandler(boards_uow, uow).handle(
        c.AddCommentCommand(MEMBER, card.id, "Bye")
    )
    (await boards_uow.boards.get(f.BOARD_ID)).remove_member(MEMBER)

    detail = await GetCardQueryHandler(boards_uow, uow).handle(
        GetCardQuery(OWNER, card.id)
    )

    assert [person.id for person in detail.people] == [MEMBER]


async def test_attachment_lifecycle(boards_uow, storage, card):
    attachment = await _attach(boards_uow, storage, card)
    (key,) = storage.objects
    assert "plan" not in key  # a name with "../" must not shape the key

    url = await GetAttachmentUrlQueryHandler(boards_uow, storage).handle(
        GetAttachmentUrlQuery(MEMBER, attachment.id)
    )
    assert url.endswith(key)

    delete = DeleteAttachmentCommandHandler(boards_uow, storage)
    with pytest.raises(BoardOwnerRequired):
        await delete.handle(c.DeleteAttachmentCommand(MEMBER, attachment.id))
    await delete.handle(c.DeleteAttachmentCommand(OWNER, attachment.id))
    assert storage.objects == {}


async def test_too_large_a_file_is_not_stored(boards_uow, storage, card):
    with pytest.raises(AttachmentTooLarge):
        await _attach(boards_uow, storage, card, b"x" * (MAX_ATTACHMENT_BYTES + 1))

    assert storage.objects == {}
    assert boards_uow.commits == 0


async def test_a_file_does_not_outlive_a_failed_save(
    boards_uow, storage, card, monkeypatch
):
    async def fail():
        raise Conflict

    monkeypatch.setattr(boards_uow, "commit", fail)
    with pytest.raises(Conflict):
        await _attach(boards_uow, storage, card)

    assert storage.objects == {}


async def test_deleting_a_board_deletes_its_files(boards_uow, storage, card):
    await _attach(boards_uow, storage, card)

    await DeleteBoardCommandHandler(boards_uow, storage).handle(
        c.DeleteBoardCommand(OWNER, card.board_id)
    )

    assert storage.objects == {}
