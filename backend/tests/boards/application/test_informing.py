"""Who is told about what, and which open browsers hear of it."""

from dataclasses import replace
from datetime import timedelta

import pytest

from boards.application import commands as c
from boards.application.exceptions import BoardNotFound
from boards.application.handlers.add_comment import AddCommentCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_event_topics import GetEventTopicsQueryHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.remind_due_cards import RemindDueCardsCommandHandler
from boards.application.handlers.watch_card import WatchCardCommandHandler
from boards.application.queries import GetEventTopicsQuery
from boards.domain.enums import BoardRole
from notifications.domain.enums import NotificationKind as Kind
from shared.domain import clock
from tests import factories as f

ME, OTHER, STRANGER = f.USER_ID, f.OTHER_USER_ID, f.STRANGER_ID


@pytest.fixture
def board(boards_uow, uow):
    board = f.make_board(members={OTHER: BoardRole.VIEWER})
    boards_uow.boards.seed(board)
    uow.users.seed(
        f.make_user(username="me"),
        f.make_user(id=OTHER, email="o@example.com", username="other"),
        f.make_user(id=STRANGER, email="s@example.com", username="stranger"),
    )
    return board


@pytest.fixture
def card(boards_uow, board):
    todo = f.make_list()
    boards_uow.lists.seed(todo)
    card = f.make_card(list_id=todo.id)
    boards_uow.cards.seed(card)
    return card


def _told(boards_uow):
    return [(row.user_id, row.kind) for row in boards_uow.notifier.rows]


async def _comment(boards_uow, uow, card, body, user=ME):
    await AddCommentCommandHandler(boards_uow, uow).handle(
        c.AddCommentCommand(user, card.id, body)
    )


async def _watch(boards_uow, card, user, watch=True):
    await WatchCardCommandHandler(boards_uow).handle(
        c.WatchCardCommand(user, card.id, watch)
    )


async def test_a_mention_reaches_people_on_the_board_only(boards_uow, uow, card):
    await _comment(boards_uow, uow, card, "@other, @stranger and @nobody: look")

    assert _told(boards_uow) == [(OTHER, Kind.MENTIONED)]
    assert f"user:{OTHER}" in boards_uow.announced
    assert f"user:{STRANGER}" not in boards_uow.announced


async def test_somebody_mentioned_hears_of_the_next_comment(boards_uow, uow, card):
    await _comment(boards_uow, uow, card, "@other look")
    await _comment(boards_uow, uow, card, "Never mind")

    assert _told(boards_uow) == [(OTHER, Kind.MENTIONED), (OTHER, Kind.COMMENTED)]
    await _watch(boards_uow, card, OTHER, watch=False)
    await _comment(boards_uow, uow, card, "One more")
    assert len(boards_uow.notifier.rows) == 2


async def test_the_new_assignee_is_told_once(boards_uow, uow, card):
    fields = replace(card.fields, assigned_to_id=OTHER)
    edit = EditCardCommandHandler(boards_uow)
    result = await edit.handle(c.EditCardCommand(ME, card.id, card.version, fields))
    assert _told(boards_uow) == [(OTHER, Kind.ASSIGNED)]

    fields = replace(card.fields, assigned_to_id=OTHER, is_completed=True)
    await edit.handle(c.EditCardCommand(ME, card.id, result.version, fields))

    assert _told(boards_uow)[1:] == [(OTHER, Kind.EDITED)]
    assert boards_uow.notifier.rows[1].text.startswith("completed ")


async def test_watcher_removed_from_the_board_is_not_told(boards_uow, uow, board, card):
    await _watch(boards_uow, card, OTHER)
    board.remove_member(OTHER)
    await _comment(boards_uow, uow, card, "Secret, @other")

    assert _told(boards_uow) == []


async def test_a_move_says_where_to(boards_uow, card):
    done = f.make_list(title="Done")
    boards_uow.lists.seed(done)
    await _watch(boards_uow, card, OTHER)

    await MoveCardCommandHandler(boards_uow).handle(
        c.MoveCardCommand(ME, card.id, done.id, 0)
    )

    (row,) = boards_uow.notifier.rows
    assert row.kind is Kind.MOVED
    assert row.text.endswith(" to Done")
    assert row.link.endswith(f"?card={card.number}")


async def test_reminder_is_sent_once_per_due_date(boards_uow, card):
    remind = RemindDueCardsCommandHandler(boards_uow)
    now = clock.now().replace(tzinfo=None)
    card.assigned_to_id = OTHER
    card.due_date = now + timedelta(hours=2)
    boards_uow.cards.seed(card)

    await remind.handle(c.RemindDueCardsCommand())
    await remind.handle(c.RemindDueCardsCommand())
    assert _told(boards_uow) == [(OTHER, Kind.DUE)]

    card.due_date = now + timedelta(hours=3)
    await remind.handle(c.RemindDueCardsCommand())
    assert len(boards_uow.notifier.rows) == 2


@pytest.mark.parametrize("hours", [-1, 48])
async def test_no_reminder_too_early_or_too_late(boards_uow, card, hours):
    card.assigned_to_id = OTHER
    card.due_date = clock.now().replace(tzinfo=None) + timedelta(hours=hours)
    boards_uow.cards.seed(card)

    await RemindDueCardsCommandHandler(boards_uow).handle(c.RemindDueCardsCommand())

    assert boards_uow.notifier.rows == []


async def test_events_of_a_board_need_access_to_it(boards_uow, board):
    handler = GetEventTopicsQueryHandler(boards_uow)

    assert await handler.handle(GetEventTopicsQuery(OTHER, board.id)) == [
        f"user:{OTHER}",
        f"board:{board.id}",
    ]
    with pytest.raises(BoardNotFound):
        await handler.handle(GetEventTopicsQuery(STRANGER, board.id))
