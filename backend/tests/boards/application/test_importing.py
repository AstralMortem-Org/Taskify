import json
from datetime import date

import pytest

from boards.application.commands import ImportBoardCommand
from boards.application.exceptions import ImportUnreadable
from boards.application.handlers.import_board import ImportBoardCommandHandler
from boards.application.importing import read
from boards.domain.enums import CardPriority, CardType, ImportSource, ListCategory
from tests import factories as f

TRELLO = json.dumps(
    {
        "name": "Trip",
        "lists": [
            {"id": "l2", "name": "Done", "pos": 2},
            {"id": "l1", "name": "Ideas", "pos": 1},
            {"id": "l3", "name": "Old", "pos": 3, "closed": True},
        ],
        "labels": [{"id": "x", "name": "", "color": "red_dark"}],
        "cards": [
            {"id": "c2", "idList": "l3", "name": "Gone", "pos": 2},
            {
                "id": "c1",
                "idList": "l1",
                "name": "Book",
                "desc": "Now",
                "pos": 1,
                "due": "2026-05-01T10:00:00.000Z",
                "idLabels": ["x", "unknown"],
            },
        ],
        "checklists": [
            {
                "idCard": "c1",
                "checkItems": [{"name": "Pay", "state": "complete", "pos": 1}],
            }
        ],
        "actions": [
            {
                "type": "commentCard",
                "data": {"card": {"id": "c1"}, "text": text},
                "memberCreator": {"fullName": "Ann"},
            }
            for text in ("second", "first")
        ],
    }
).encode()

JIRA = (
    b"Summary,Issue key,Issue Type,Status,Status Category,Priority,Labels,Labels,"
    b"Parent key,Due date,Custom field (Story Points),Project name,Comment\n"
    b"Login,WEB-2,Story,Coding,In Progress,Highest,ui,auth,WEB-1,"
    b'01/May/26 10:00 AM,3.0,Website,"01/Apr/26;ann;Hi, you"\n'
    b"Accounts,WEB-1,Epic,Shipped,Done,Low,,,,,,Website,\n"
    b"Odd,WEB-3,Sub-task,Coding,In Progress,,,,WEB-1,soon,many,Website,\n"
)


def test_reads_trello():
    board = read(ImportSource.TRELLO, TRELLO)
    assert board.title == "Trip"
    assert board.lists == [
        ("Ideas", ListCategory.TODO),
        ("Done", ListCategory.DONE),
    ]
    book, gone = board.cards
    assert (book.list_index, book.labels) == (0, {"red"})
    assert book.due_date.isoformat() == "2026-05-01T10:00:00"
    assert book.checklist == [("Pay", True)]
    assert book.comments == ["Ann: first", "Ann: second"]
    assert gone.is_archived


def test_reads_jira():
    board = read(ImportSource.JIRA, b"\xef\xbb\xbf" + JIRA)
    assert board.title == "Website"
    assert board.lists == [
        ("Coding", ListCategory.IN_PROGRESS),
        ("Shipped", ListCategory.DONE),
    ]
    login, accounts, odd = board.cards
    assert (login.type, login.priority) == (CardType.STORY, CardPriority.URGENT)
    assert (login.estimate, login.labels) == (3, {"ui", "auth"})
    assert login.due_date.date() == date(2026, 5, 1)
    assert login.parent_index == 1
    assert accounts.is_completed
    # A subtask right under an epic is not a thing here.
    assert (odd.parent_index, odd.due_date, odd.estimate) == (None, None, None)


@pytest.mark.parametrize(
    "data",
    [b"", b"[]", b"{}", b"null", b"\xff\xfe", b"[" * 100_000, b'{"lists": [1]}'],
)
@pytest.mark.parametrize("source", list(ImportSource))
def test_says_so_when_it_is_something_else(source, data):
    with pytest.raises(ImportUnreadable):
        read(source, data)


async def test_importing_twice_makes_two_boards(boards_uow, workspaces_uow):
    handler = ImportBoardCommandHandler(boards_uow, workspaces_uow)
    command = ImportBoardCommand(f.USER_ID, None, ImportSource.JIRA, None, JIRA)
    first, second = await handler.handle(command), await handler.handle(command)
    assert first.id != second.id
    for board in (first, second):
        cards = await boards_uow.cards.list_by_board(board.id)
        assert sorted(card.number for card in cards) == [1, 2, 3]
        login = next(card for card in cards if card.title == "Login")
        epic = next(card for card in cards if card.title == "Accounts")
        assert login.parent_id == epic.id
        assert [c.body for c in await boards_uow.comments.list_by_card(login.id)]
