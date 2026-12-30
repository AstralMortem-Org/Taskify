"""Who may do what: strangers get 404, members may edit, only owners delete."""

from datetime import date

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    AttachmentNotFound,
    BoardNotFound,
    BoardOwnerRequired,
    CardNotFound,
    ChecklistItemNotFound,
    CommentNotFound,
    LabelNotFound,
    ListNotFound,
    WorklogNotFound,
)
from boards.application.handlers.add_attachment import AddAttachmentCommandHandler
from boards.application.handlers.add_checklist_item import (
    AddChecklistItemCommandHandler,
)
from boards.application.handlers.add_comment import AddCommentCommandHandler
from boards.application.handlers.create_label import CreateLabelCommandHandler
from boards.application.handlers.create_list import CreateListCommandHandler
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.delete_list import DeleteListCommandHandler
from boards.application.handlers.delete_worklog import DeleteWorklogCommandHandler
from boards.application.handlers.edit_board import EditBoardCommandHandler
from boards.application.handlers.edit_checklist_item import (
    EditChecklistItemCommandHandler,
)
from boards.application.handlers.edit_comment import EditCommentCommandHandler
from boards.application.handlers.edit_label import EditLabelCommandHandler
from boards.application.handlers.edit_list import EditListCommandHandler
from boards.application.handlers.get_attachment_url import GetAttachmentUrlQueryHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.application.handlers.log_work import LogWorkCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.move_list import MoveListCommandHandler
from boards.application.handlers.remove_member import RemoveMemberCommandHandler
from boards.application.handlers.run_timer import RunTimerCommandHandler
from boards.application.handlers.set_background_image import (
    SetBackgroundImageCommandHandler,
)
from boards.application.handlers.set_board_visibility import (
    SetBoardVisibilityCommandHandler,
)
from boards.application.handlers.set_card_look import SetCardLookCommandHandler
from boards.application.queries import GetAttachmentUrlQuery, GetCardQuery
from boards.domain.entities import Attachment, ChecklistItem, Comment, Worklog
from boards.domain.enums import CardField, ListCategory
from tests import factories as f
from tests.fakes import FakeStorage

MEMBER = f.OTHER_USER_ID


@pytest.fixture
def seeded(boards_uow):
    board = f.make_board(member_ids={MEMBER})
    board_list = f.make_list()
    card = f.make_card(list_id=board_list.id)
    boards_uow.boards.seed(board)
    boards_uow.lists.seed(board_list)
    boards_uow.cards.seed(card)
    return board, board_list, card


def _with_storage(handler):
    return lambda uow: handler(uow, FakeStorage())


def _shared_actions(user, board, board_list, card):
    return [
        (
            EditBoardCommandHandler,
            c.EditBoardCommand(user, board.id, "T", None, None, None),
            BoardNotFound,
        ),
        (
            _with_storage(SetBackgroundImageCommandHandler),
            c.SetBackgroundImageCommand(user, board.id, None),
            BoardNotFound,
        ),
        (
            SetCardLookCommandHandler,
            c.SetCardLookCommand(user, board.id, frozenset({CardField.KEY})),
            BoardNotFound,
        ),
        (
            CreateListCommandHandler,
            c.CreateListCommand(user, board.id, "T"),
            BoardNotFound,
        ),
        (
            EditListCommandHandler,
            c.EditListCommand(user, board_list.id, "T", ListCategory.TODO, None),
            ListNotFound,
        ),
        (
            MoveListCommandHandler,
            c.MoveListCommand(user, board_list.id, 0),
            ListNotFound,
        ),
        (
            MoveCardCommandHandler,
            c.MoveCardCommand(user, card.id, board_list.id, 0),
            CardNotFound,
        ),
    ]


def _owner_actions(user, board, board_list, card):
    return [
        (
            SetBoardVisibilityCommandHandler,
            c.SetBoardVisibilityCommand(user, board.id, True, False),
            BoardNotFound,
        ),
        (
            RemoveMemberCommandHandler,
            c.RemoveMemberCommand(user, board.id, MEMBER),
            BoardNotFound,
        ),
        (
            _with_storage(DeleteCardCommandHandler),
            c.DeleteCardCommand(user, card.id),
            CardNotFound,
        ),
        (
            _with_storage(DeleteListCommandHandler),
            c.DeleteListCommand(user, board_list.id),
            ListNotFound,
        ),
        (
            _with_storage(DeleteBoardCommandHandler),
            c.DeleteBoardCommand(user, board.id),
            BoardNotFound,
        ),
    ]


async def test_members_may_edit(boards_uow, seeded):
    for handler, command, _ in _shared_actions(MEMBER, *seeded):
        await handler(boards_uow).handle(command)

    assert boards_uow.commits == 7


async def test_members_may_not_manage_or_delete(boards_uow, seeded):
    for handler, command, _ in _owner_actions(MEMBER, *seeded):
        with pytest.raises(BoardOwnerRequired):
            await handler(boards_uow).handle(command)

    assert boards_uow.commits == 0


async def test_owners_may_manage_and_delete(boards_uow, seeded):
    for handler, command, _ in _owner_actions(f.USER_ID, *seeded):
        await handler(boards_uow).handle(command)

    assert boards_uow.commits == 5


async def test_strangers_see_nothing(boards_uow, seeded):
    actions = _shared_actions(f.STRANGER_ID, *seeded)
    actions += _owner_actions(f.STRANGER_ID, *seeded)
    for handler, command, error in actions:
        with pytest.raises(error):
            await handler(boards_uow).handle(command)

    assert boards_uow.commits == 0


async def test_strangers_see_nothing_inside_a_card(boards_uow, uow, storage, seeded):
    board, _, card = seeded
    stranger = f.STRANGER_ID
    label = f.make_label()
    item = ChecklistItem.create(card_id=card.id, title="Step", position=0)
    comment = Comment.create(card_id=card.id, author_id=f.USER_ID, body="Hi")
    attachment = Attachment.create(
        card=card,
        uploaded_by_id=f.USER_ID,
        filename="a.txt",
        content_type="text/plain",
        size=1,
    )
    boards_uow.labels.seed(label)
    boards_uow.checklist.seed(item)
    boards_uow.comments.seed(comment)
    worklog = Worklog.create(
        card_id=card.id, author_id=f.USER_ID, day=date(2027, 1, 4), minutes=5, note=""
    )
    boards_uow.attachments.seed(attachment)
    boards_uow.worklogs.seed(worklog)

    attempts = [
        (
            GetCardQueryHandler(boards_uow, uow),
            GetCardQuery(stranger, card.id),
            CardNotFound,
        ),
        (
            CreateLabelCommandHandler(boards_uow),
            c.CreateLabelCommand(stranger, board.id, "L", "#000000"),
            BoardNotFound,
        ),
        (
            EditLabelCommandHandler(boards_uow),
            c.EditLabelCommand(stranger, label.id, "L", "#000000"),
            LabelNotFound,
        ),
        (
            AddChecklistItemCommandHandler(boards_uow),
            c.AddChecklistItemCommand(stranger, card.id, "T"),
            CardNotFound,
        ),
        (
            EditChecklistItemCommandHandler(boards_uow),
            c.EditChecklistItemCommand(stranger, item.id, "T", True),
            ChecklistItemNotFound,
        ),
        (
            AddCommentCommandHandler(boards_uow, uow),
            c.AddCommentCommand(stranger, card.id, "T"),
            CardNotFound,
        ),
        (
            EditCommentCommandHandler(boards_uow),
            c.EditCommentCommand(stranger, comment.id, "T"),
            CommentNotFound,
        ),
        (
            LogWorkCommandHandler(boards_uow),
            c.LogWorkCommand(stranger, card.id, date(2027, 1, 4), 5, "", False),
            CardNotFound,
        ),
        (
            DeleteWorklogCommandHandler(boards_uow),
            c.DeleteWorklogCommand(stranger, worklog.id),
            WorklogNotFound,
        ),
        (
            RunTimerCommandHandler(boards_uow),
            c.RunTimerCommand(stranger, card.id, True),
            CardNotFound,
        ),
        (
            AddAttachmentCommandHandler(boards_uow, storage),
            c.AddAttachmentCommand(stranger, card.id, "a", "text/plain", b"x"),
            CardNotFound,
        ),
        (
            GetAttachmentUrlQueryHandler(boards_uow, storage),
            GetAttachmentUrlQuery(stranger, attachment.id),
            AttachmentNotFound,
        ),
    ]
    for handler, message, error in attempts:
        with pytest.raises(error):
            await handler.handle(message)

    assert boards_uow.commits == 0
    assert storage.objects == {}
