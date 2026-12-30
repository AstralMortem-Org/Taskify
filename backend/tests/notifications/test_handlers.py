import uuid
from datetime import timedelta

import pytest

from notifications.application.commands import (
    MarkReadCommand,
    SendNotificationEmailsCommand,
)
from notifications.application.handlers.list_notifications import (
    ListNotificationsQueryHandler,
)
from notifications.application.handlers.mark_read import MarkReadCommandHandler
from notifications.application.handlers.send_notification_emails import (
    DELAY,
    SendNotificationEmailsCommandHandler,
)
from notifications.application.queries import ListNotificationsQuery
from notifications.domain.entities import Notification
from notifications.domain.enums import NotificationKind
from shared.domain import clock
from tests import factories as f
from tests.fakes import FakeNotificationUnitOfWork

ME, ACTOR = f.USER_ID, f.OTHER_USER_ID


@pytest.fixture
def notes():
    return FakeNotificationUnitOfWork()


async def _tell(notes, text, *, user=ME, age=DELAY + timedelta(minutes=1)):
    item = Notification.create(
        user_id=user,
        kind=NotificationKind.MOVED,
        actor_id=ACTOR,
        subject_id=uuid.uuid4(),
        text=text,
        link="/boards/1?card=1",
    )
    item.created_at = clock.now() - age
    await notes.notifications.add([item])
    return item


def _seed_users(uow, **changes):
    uow.users.seed(
        f.make_user(**changes),
        f.make_user(id=ACTOR, email="a@example.com", username="anna", full_name=None),
    )


async def _send(notes, uow, email_sender):
    await SendNotificationEmailsCommandHandler(
        notes, uow, email_sender, "https://app.test"
    ).handle(SendNotificationEmailsCommand())


async def test_unread_ones_go_out_in_one_email_once(notes, uow, email_sender):
    _seed_users(uow)
    await _tell(notes, "moved ROAD-1")
    await _tell(notes, "moved ROAD-2")
    seen = await _tell(notes, "moved ROAD-3")
    await _tell(notes, "moved ROAD-4", age=timedelta(0))
    await MarkReadCommandHandler(notes).handle(MarkReadCommand(ME, [seen.id]))

    await _send(notes, uow, email_sender)
    await _send(notes, uow, email_sender)

    (sent,) = email_sender.sent
    assert sent.subject == "2 new notifications"
    assert "anna moved ROAD-1\nhttps://app.test/boards/1?card=1" in sent.body
    assert "ROAD-3" not in sent.body
    assert "ROAD-4" not in sent.body


async def test_no_email_to_an_address_nobody_confirmed(notes, uow, email_sender):
    _seed_users(uow, email_verified=False)
    await _tell(notes, "moved ROAD-1")

    await _send(notes, uow, email_sender)

    assert email_sender.sent == []


async def test_no_email_once_turned_off(notes, uow, email_sender):
    _seed_users(uow)
    (await uow.users.get(ME)).update_profile(email_notifications=False)
    await _tell(notes, "moved ROAD-1")

    await _send(notes, uow, email_sender)

    assert email_sender.sent == []


async def test_people_see_and_read_only_their_own(notes, uow):
    _seed_users(uow)
    mine = await _tell(notes, "moved ROAD-1")
    foreign = await _tell(notes, "moved ROAD-2", user=ACTOR)

    await MarkReadCommandHandler(notes).handle(MarkReadCommand(ACTOR, [mine.id]))
    result = await ListNotificationsQueryHandler(notes, uow).handle(
        ListNotificationsQuery(ME)
    )

    assert [item.notification for item in result.items] == [mine]
    assert result.items[0].actor.username == "anna"
    assert result.unread == 1

    await MarkReadCommandHandler(notes).handle(MarkReadCommand(ME, None))
    assert mine.read_at
    assert not foreign.read_at
