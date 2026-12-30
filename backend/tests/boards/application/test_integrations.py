import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    BoardNotFound,
    InvalidAutomation,
    InvalidSignature,
    WebhookAddressRefused,
)
from boards.application.handlers.add_automation import AddAutomationCommandHandler
from boards.application.handlers.add_webhook import AddWebhookCommandHandler
from boards.application.handlers.connect_github import ConnectGitHubCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.deliver_webhooks import DeliverWebhooksCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.receive_github_event import (
    ReceiveGitHubEventCommandHandler,
)
from boards.application.ports.webhook_sender import IWebhookSender, SendResult
from boards.domain.enums import (
    ActivityKind,
    AutomatedAction,
    CardPriority,
    ListCategory,
    PullRequestState,
    Trigger,
)
from boards.infrastructure.secrets import DerivedSecrets
from shared.application.exceptions import ApplicationError
from tests import factories as f

SECRETS = DerivedSecrets("master")
URL = "https://github.com/acme/app/pull/1"


class FakeSender(IWebhookSender):
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.sent = []

    async def is_allowed(self, url):
        return self.allowed

    async def send(self, url, body, headers):
        self.sent.append((url, body, headers))
        return SendResult(500, "Answered 500")


@pytest.fixture
def lists(boards_uow):
    boards_uow.boards.seed(f.make_board())
    todo, done = f.make_list(), f.make_list(title="Done", position=1)
    done.category = ListCategory.DONE
    boards_uow.lists.seed(todo, done)
    return todo, done


@pytest.fixture
def rule(boards_uow, lists):
    async def add(trigger, action, value=None, list_id=None, user_id=f.USER_ID):
        return await AddAutomationCommandHandler(boards_uow).handle(
            c.AddAutomationCommand(user_id, f.BOARD_ID, trigger, list_id, action, value)
        )

    return add


@pytest.fixture
def github(boards_uow, lists):
    """Sends events signed like GitHub does."""

    async def connect():
        connection = await ConnectGitHubCommandHandler(boards_uow, SECRETS).handle(
            c.ConnectGitHubCommand(f.USER_ID, f.BOARD_ID)
        )

        async def send(event, payload, secret=connection.secret):
            body = json.dumps(payload).encode()
            digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            await ReceiveGitHubEventCommandHandler(boards_uow, SECRETS).handle(
                c.ReceiveGitHubEventCommand(
                    connection.id, event, f"sha256={digest}", body
                )
            )

        return send

    return connect


def pull_request(title="ROAD-1 login", **fields):
    return {"pull_request": {"title": title, "html_url": URL, "state": "open"} | fields}


async def add_card(uow, list_id):
    return await CreateCardCommandHandler(uow).handle(
        c.CreateCardCommand(f.USER_ID, list_id, "Card")
    )


async def test_rules_run_in_order_and_start_no_others(boards_uow, lists, rule):
    todo, done = lists
    await rule(Trigger.CARD_CREATED, AutomatedAction.SET_PRIORITY, "high")
    await rule(Trigger.CARD_CREATED, AutomatedAction.MOVE, str(done.id))
    # Would send the card back for ever, were it started by the rule above.
    await rule(Trigger.CARD_MOVED, AutomatedAction.MOVE, str(todo.id), done.id)
    created = await add_card(boards_uow, todo.id)
    card = await boards_uow.cards.get(created.id)
    assert card.priority is CardPriority.HIGH
    assert card.list_id == done.id
    assert card.is_completed


async def test_a_rule_is_about_one_list(boards_uow, lists, rule):
    todo, done = lists
    await rule(
        Trigger.CARD_MOVED, AutomatedAction.ASSIGN, str(f.USER_ID.value), done.id
    )
    created = await add_card(boards_uow, todo.id)
    card = await boards_uow.cards.get(created.id)
    assert card.assigned_to_id is None
    await MoveCardCommandHandler(boards_uow).handle(
        c.MoveCardCommand(f.USER_ID, card.id, done.id, 0)
    )
    assert (await boards_uow.cards.get(card.id)).assigned_to_id == f.USER_ID


async def test_refuses_rules_about_what_the_board_does_not_have(lists, rule):
    elsewhere = f.make_list()
    for trigger, action, value, list_id in (
        (Trigger.CARD_CREATED, AutomatedAction.MOVE, str(elsewhere.id), None),
        (Trigger.CARD_CREATED, AutomatedAction.ASSIGN, str(f.STRANGER_ID), None),
        (Trigger.CARD_CREATED, AutomatedAction.SET_PRIORITY, "huge", None),
        (Trigger.CARD_CREATED, AutomatedAction.COMPLETE, None, lists[0].id),
        (Trigger.CARD_MOVED, AutomatedAction.COMPLETE, None, None),
    ):
        with pytest.raises(InvalidAutomation):
            await rule(trigger, action, value, list_id)
    with pytest.raises(BoardNotFound):
        await rule(
            Trigger.CARD_CREATED, AutomatedAction.COMPLETE, user_id=f.STRANGER_ID
        )


async def test_a_merged_pull_request_shows_and_runs_the_rules(
    boards_uow, lists, rule, github
):
    todo, done = lists
    card = await add_card(boards_uow, todo.id)
    await rule(Trigger.PULL_REQUEST_MERGED, AutomatedAction.MOVE, str(done.id))
    send = await github()
    await send("pull_request", pull_request())
    assert (await boards_uow.cards.get(card.id)).list_id == todo.id
    for _ in range(2):  # GitHub may send it again
        await send("pull_request", pull_request(state="closed", merged=True))
    [link] = await boards_uow.dev_links.list_by_card(card.id)
    assert link.state is PullRequestState.MERGED
    assert (await boards_uow.cards.get(card.id)).list_id == done.id
    activity = await boards_uow.activities.list_by_card(card.id, limit=20)
    told = [item for item in activity if item.kind is ActivityKind.PULL_REQUEST]
    assert len(told) == 2


async def test_links_commits_but_not_unsafe_addresses(boards_uow, lists, github):
    card = await add_card(boards_uow, lists[0].id)
    send = await github()
    commits = [
        {"message": "Fix ROAD-1\n\nLong story", "url": "https://github.com/c/1"},
        {"message": "ROAD-1", "url": "javascript:alert(1)"},
        {"message": "ROAD-404", "url": "https://github.com/c/2"},
    ]
    await send("push", {"commits": commits})
    [link] = await boards_uow.dev_links.list_by_card(card.id)
    assert (link.title, link.state) == ("Fix ROAD-1", None)


async def test_reads_events_sent_as_a_form(boards_uow, lists, github):
    card = await add_card(boards_uow, lists[0].id)
    connection = await ConnectGitHubCommandHandler(boards_uow, SECRETS).handle(
        c.ConnectGitHubCommand(f.USER_ID, f.BOARD_ID)
    )
    body = urlencode({"payload": json.dumps(pull_request())}).encode()
    digest = hmac.new(connection.secret.encode(), body, hashlib.sha256).hexdigest()
    await ReceiveGitHubEventCommandHandler(boards_uow, SECRETS).handle(
        c.ReceiveGitHubEventCommand(
            connection.id, "pull_request", f"sha256={digest}", body
        )
    )
    assert await boards_uow.dev_links.list_by_card(card.id)


async def test_only_the_current_secret_is_good(boards_uow, lists, github):
    card = await add_card(boards_uow, lists[0].id)
    old = await github()
    with pytest.raises(InvalidSignature):
        await old("pull_request", pull_request(), secret="guess")
    await github()
    with pytest.raises(InvalidSignature):
        await old("pull_request", pull_request())
    assert not await boards_uow.dev_links.list_by_card(card.id)


async def test_webhooks_hear_of_changes_signed(boards_uow, lists):
    sender = FakeSender()
    webhook = await AddWebhookCommandHandler(boards_uow, SECRETS, sender).handle(
        c.AddWebhookCommand(f.USER_ID, f.BOARD_ID, "https://example.com/x")
    )
    await add_card(boards_uow, lists[0].id)
    await DeliverWebhooksCommandHandler(boards_uow, SECRETS, sender).handle(
        c.DeliverWebhooksCommand()
    )
    [(url, body, headers)] = sender.sent
    digest = hmac.new(webhook.secret.encode(), body, hashlib.sha256).hexdigest()
    assert url == "https://example.com/x"
    assert headers["X-Taskify-Signature-256"] == f"sha256={digest}"
    assert json.loads(body)["card"]["key"] == "ROAD-1"
    assert [error for _, error in boards_uow.webhooks.settled] == ["Answered 500"]


async def test_webhooks_do_not_lead_inside(boards_uow, lists):
    handler = AddWebhookCommandHandler(boards_uow, SECRETS, FakeSender(allowed=False))
    with pytest.raises(WebhookAddressRefused):
        await handler.handle(
            c.AddWebhookCommand(f.USER_ID, f.BOARD_ID, "http://10.0.0.1")
        )


async def test_editors_do_not_manage_integrations(boards_uow, lists):
    board = f.make_board(member_ids={f.STRANGER_ID})
    boards_uow.boards.seed(board)
    with pytest.raises(ApplicationError):
        await ConnectGitHubCommandHandler(boards_uow, SECRETS).handle(
            c.ConnectGitHubCommand(f.STRANGER_ID, f.BOARD_ID)
        )
