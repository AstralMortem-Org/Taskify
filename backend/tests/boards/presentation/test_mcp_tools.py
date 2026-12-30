import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AccessToken
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser

from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.presentation import mcp_tools
from shared.presentation.mcp import create_mcp
from tests import factories as f
from users.presentation.mcp_auth import MCP_SCOPE, WRITE_SCOPE


@pytest.fixture
def todo(boards_uow):
    boards_uow.boards.seed(f.make_board())
    todo = f.make_list()
    boards_uow.lists.seed(todo)
    return todo


@pytest.fixture
def client(boards_uow, uow, monkeypatch):
    def use(name, handler):
        async def provide():
            return handler

        monkeypatch.setattr(mcp_tools, name, provide)

    use("_create_card", CreateCardCommandHandler(boards_uow))
    use("_edit_card", EditCardCommandHandler(boards_uow))
    use("_get_card", GetCardQueryHandler(boards_uow, uow))
    server = create_mcp(
        name="test",
        instructions="",
        auth=None,
        registrations=[mcp_tools.register_board_tools],
    )

    def connect(*scopes):
        token = AccessToken(
            token="t", client_id=str(f.USER_ID), scopes=[MCP_SCOPE, *scopes]
        )
        auth_context_var.set(AuthenticatedUser(token))
        return Client(server)

    return connect


async def test_changes_only_what_is_given_and_clears_what_is_named(client, todo):
    async with client(WRITE_SCOPE) as mcp:
        made = await mcp.call_tool(
            "create_card", {"column_id": str(todo.id), "title": "Card"}
        )
        card_id = made.data["id"]
        await mcp.call_tool(
            "update_card",
            {"card_id": card_id, "estimate": 3, "due_date": "2026-05-01T10:00"},
        )
        changed = await mcp.call_tool(
            "update_card",
            {"card_id": card_id, "priority": "high", "clear": ["due_date"]},
        )
    assert changed.data["title"] == "Card"
    assert changed.data["estimate"] == 3
    assert changed.data["priority"] == "high"
    assert "due_date" not in changed.data


async def test_says_what_is_wrong(client, todo):
    async with client(WRITE_SCOPE) as mcp:
        with pytest.raises(ToolError, match="list not found"):
            await mcp.call_tool(
                "create_card", {"column_id": str(f.STRANGER_ID), "title": "Card"}
            )
        with pytest.raises(ToolError, match="title"):
            await mcp.call_tool(
                "create_card", {"column_id": str(todo.id), "title": " "}
            )


async def test_nothing_deletes(client):
    async with client(WRITE_SCOPE) as mcp:
        names = {tool.name for tool in await mcp.list_tools()}
    assert names == {tool.__name__ for tool in mcp_tools._READ + mcp_tools._WRITE}
    assert not any("delete" in name for name in names)


async def test_a_read_only_key_cannot_write(client, todo):
    async with client() as mcp:
        names = {tool.name for tool in await mcp.list_tools()}
        with pytest.raises(ToolError, match="Unknown tool"):
            await mcp.call_tool(
                "create_card", {"column_id": str(todo.id), "title": "Card"}
            )
    assert names == {tool.__name__ for tool in mcp_tools._READ}
