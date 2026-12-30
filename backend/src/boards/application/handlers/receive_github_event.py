import hashlib
import hmac
import json
from typing import Any
from urllib.parse import parse_qs

from boards.application import access, automation, history
from boards.application.commands import ReceiveGitHubEventCommand
from boards.application.exceptions import InvalidSignature
from boards.application.ports.secrets import ISecrets
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.card_keys import find_card_numbers
from boards.domain.entities import Board, Card, DevLink, GitHubConnection
from boards.domain.enums import (
    ActivityKind,
    DevLinkKind,
    PullRequestState,
    Trigger,
)
from boards.domain.ids import DevLinkID
from shared.application.handlers import CommandHandler

_TRIGGERS = {
    PullRequestState.OPEN: Trigger.PULL_REQUEST_OPENED,
    PullRequestState.MERGED: Trigger.PULL_REQUEST_MERGED,
}


class ReceiveGitHubEventCommandHandler(CommandHandler[ReceiveGitHubEventCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, secrets: ISecrets):
        self._uow = uow
        self._secrets = secrets

    async def handle(self, cmd: ReceiveGitHubEventCommand) -> None:
        self._check_signature(cmd)
        if cmd.event not in ("pull_request", "push"):
            return
        async with self._uow:
            connection = await self._uow.github.get(cmd.connection_id)
            board = (
                await self._uow.boards.get(connection.board_id) if connection else None
            )
            if connection is None or board is None:
                raise InvalidSignature()  # as if it had never been there
            payload = _read(cmd.body)
            # GitHub may tell of the same thing twice at once.
            await self._uow.boards.lock(board.id)
            if cmd.event == "push":
                await self._take_commits(payload, board)
            else:
                await self._take_pull_request(payload, board, connection)
            self._uow.announce(access.board_topic(board.id))
            await self._uow.commit()

    def _check_signature(self, cmd: ReceiveGitHubEventCommand) -> None:
        secret = self._secrets.derive("github", cmd.connection_id.value)
        expected = hmac.new(secret.encode(), cmd.body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(
            f"sha256={expected}".encode(), cmd.signature.encode()
        ):
            raise InvalidSignature()

    async def _take_commits(self, payload: dict[str, Any], board: Board) -> None:
        for commit in payload.get("commits") or []:
            message, url = _text(commit, "message"), _text(commit, "url")
            for card in await self._find_cards(board, [message]):
                await self._link(
                    card, DevLinkKind.COMMIT, url, message.split("\n")[0], None
                )

    async def _take_pull_request(
        self, payload: dict[str, Any], board: Board, connection: GitHubConnection
    ) -> None:
        request = payload.get("pull_request") or {}
        title, url = _text(request, "title"), _text(request, "html_url")
        if request.get("merged"):
            state = PullRequestState.MERGED
        elif request.get("state") == "closed":
            state = PullRequestState.CLOSED
        else:
            state = PullRequestState.OPEN
        named = [title, _text(request, "body"), _text(request.get("head"), "ref")]
        for card in await self._find_cards(board, named):
            if not await self._link(card, DevLinkKind.PULL_REQUEST, url, title, state):
                continue
            await history.record(
                self._uow,
                card,
                board,
                connection.created_by_id,
                ActivityKind.PULL_REQUEST,
                title=title,
                url=url,
                state=state,
            )
            if state in _TRIGGERS:
                await automation.run(
                    self._uow, card, board, connection.created_by_id, _TRIGGERS[state]
                )

    async def _find_cards(self, board: Board, texts: list[str]) -> list[Card]:
        found = [
            await self._uow.cards.get_by_number(board.id, number)
            for number in find_card_numbers(board.key, texts)
        ]
        return [card for card in found if card]

    async def _link(
        self,
        card: Card,
        kind: DevLinkKind,
        url: str,
        title: str,
        state: PullRequestState | None,
    ) -> bool:
        """False when the card has it already in that state."""
        if not url.startswith("https://") or len(url) > 2000:
            return False
        title = title[:255]
        for link in await self._uow.dev_links.list_by_card(card.id):
            if link.url == url:
                is_news = link.state is not state
                if is_news or link.title != title:
                    link.title, link.state = title, state
                    await self._uow.dev_links.update(link)
                return is_news
        await self._uow.dev_links.add(
            DevLink(
                id=DevLinkID(),
                card_id=card.id,
                kind=kind,
                url=url,
                title=title,
                state=state,
            )
        )
        await self._uow.flush()
        return True


def _read(body: bytes) -> dict[str, Any]:
    # The signature is good, so this is as GitHub made it: JSON, or a form with JSON in it.
    if body.startswith(b"payload="):
        body = parse_qs(body)[b"payload"][0]
    payload = json.loads(body)
    return payload if isinstance(payload, dict) else {}


def _text(source: Any, key: str) -> str:
    value = source.get(key) if isinstance(source, dict) else None
    return value.replace("\0", "") if isinstance(value, str) else ""
