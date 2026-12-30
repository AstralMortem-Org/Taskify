from datetime import timedelta

import pytest

from shared.domain import clock
from tests import factories as f
from users.application.exceptions import UserNotFound
from users.domain.value_objects import Email
from workspaces.application import commands as c
from workspaces.application.exceptions import (
    InvitationClosed,
    InvitationForAnotherEmail,
    InvitationNotFound,
    WorkspaceAdminRequired,
    WorkspaceNotEmpty,
    WorkspaceNotFound,
)
from workspaces.application.handlers.accept_invitation import (
    AcceptInvitationCommandHandler,
)
from workspaces.application.handlers.create_workspace import (
    CreateWorkspaceCommandHandler,
)
from workspaces.application.handlers.delete_workspace import (
    DeleteWorkspaceCommandHandler,
)
from workspaces.application.handlers.get_workspace import GetWorkspaceQueryHandler
from workspaces.application.handlers.invite import InviteCommandHandler
from workspaces.application.handlers.list_workspaces import ListWorkspacesQueryHandler
from workspaces.application.handlers.remove_workspace_member import (
    RemoveWorkspaceMemberCommandHandler,
)
from workspaces.application.handlers.rename_workspace import (
    RenameWorkspaceCommandHandler,
)
from workspaces.application.handlers.revoke_invitation import (
    RevokeInvitationCommandHandler,
)
from workspaces.application.handlers.set_time_rules import SetTimeRulesCommandHandler
from workspaces.application.handlers.set_workspace_member import (
    SetWorkspaceMemberCommandHandler,
)
from workspaces.application.queries import GetWorkspaceQuery, ListWorkspacesQuery
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.exceptions import LastWorkspaceAdmin

WS, ADMIN, MEMBER, NEW = f.WORKSPACE_ID, f.ADMIN_ID, f.USER_ID, f.OTHER_USER_ID


@pytest.fixture
def new_user(uow):
    user = f.make_user(id=NEW, email="new@example.com", username="new")
    uow.users.seed(user)
    return user


async def _invite(workspaces_uow, email_sender, role=WorkspaceRole.MEMBER) -> str:
    await InviteCommandHandler(workspaces_uow, email_sender, "https://app.test").handle(
        c.InviteCommand(ADMIN, WS, Email("new@example.com"), role)
    )
    return email_sender.sent[-1].body.split("token=")[1].split()[0]


async def test_only_admins_manage(workspaces_uow, uow, email_sender, new_user):
    member, admin = WorkspaceRole.MEMBER, WorkspaceRole.ADMIN
    actions = [
        (
            RenameWorkspaceCommandHandler(workspaces_uow),
            lambda user: c.RenameWorkspaceCommand(user, WS, "N"),
        ),
        (
            SetTimeRulesCommandHandler(workspaces_uow),
            lambda user: c.SetTimeRulesCommand(user, WS, 450, True),
        ),
        (
            SetWorkspaceMemberCommandHandler(workspaces_uow, uow),
            lambda user: c.SetWorkspaceMemberCommand(user, WS, NEW, member),
        ),
        (
            RemoveWorkspaceMemberCommandHandler(workspaces_uow),
            lambda user: c.RemoveWorkspaceMemberCommand(user, WS, NEW),
        ),
        (
            InviteCommandHandler(workspaces_uow, email_sender, ""),
            lambda user: c.InviteCommand(user, WS, Email("a@example.com"), admin),
        ),
        (
            DeleteWorkspaceCommandHandler(workspaces_uow),
            lambda user: c.DeleteWorkspaceCommand(user, WS),
        ),
    ]
    for handler, command in actions:
        with pytest.raises(WorkspaceAdminRequired):
            await handler.handle(command(MEMBER))
        with pytest.raises(WorkspaceNotFound):
            await handler.handle(command(f.STRANGER_ID))
    assert (workspaces_uow.commits, email_sender.sent) == (0, [])

    for handler, command in actions:
        await handler.handle(command(ADMIN))
    assert workspaces_uow.commits == 6


async def test_the_last_admin_stays(workspaces_uow, uow):
    uow.users.seed(f.make_user(id=ADMIN))
    with pytest.raises(LastWorkspaceAdmin):
        await RemoveWorkspaceMemberCommandHandler(workspaces_uow).handle(
            c.RemoveWorkspaceMemberCommand(ADMIN, WS, ADMIN)
        )
    with pytest.raises(LastWorkspaceAdmin):
        await SetWorkspaceMemberCommandHandler(workspaces_uow, uow).handle(
            c.SetWorkspaceMemberCommand(ADMIN, WS, ADMIN, WorkspaceRole.VIEWER)
        )


async def test_anybody_may_leave(workspaces_uow):
    await RemoveWorkspaceMemberCommandHandler(workspaces_uow).handle(
        c.RemoveWorkspaceMemberCommand(MEMBER, WS, MEMBER)
    )

    assert MEMBER not in (await workspaces_uow.workspaces.get(WS)).roles


async def test_unknown_user_cannot_be_added(workspaces_uow, uow):
    with pytest.raises(UserNotFound):
        await SetWorkspaceMemberCommandHandler(workspaces_uow, uow).handle(
            c.SetWorkspaceMemberCommand(ADMIN, WS, NEW, WorkspaceRole.MEMBER)
        )


async def test_workspace_with_boards_is_not_deleted(workspaces_uow):
    workspaces_uow.workspaces.with_boards.add(WS)

    with pytest.raises(WorkspaceNotEmpty):
        await DeleteWorkspaceCommandHandler(workspaces_uow).handle(
            c.DeleteWorkspaceCommand(ADMIN, WS)
        )


async def test_created_workspace_is_listed_for_its_admin(workspaces_uow):
    created = await CreateWorkspaceCommandHandler(workspaces_uow).handle(
        c.CreateWorkspaceCommand(NEW, "Mine")
    )

    listed = await ListWorkspacesQueryHandler(workspaces_uow).handle(
        ListWorkspacesQuery(NEW)
    )
    assert listed == [created]
    assert created.role is WorkspaceRole.ADMIN


async def test_only_admins_see_invitations(workspaces_uow, uow, email_sender):
    await _invite(workspaces_uow, email_sender)
    handler = GetWorkspaceQueryHandler(workspaces_uow, uow)

    seen = [
        len((await handler.handle(GetWorkspaceQuery(user, WS))).invitations)
        for user in (ADMIN, MEMBER)
    ]
    assert seen == [1, 0]


class TestInvitation:
    @pytest.fixture
    def accept(self, workspaces_uow, uow):
        return AcceptInvitationCommandHandler(workspaces_uow, uow)

    async def test_works_once(self, accept, workspaces_uow, email_sender, new_user):
        token = await _invite(workspaces_uow, email_sender, WorkspaceRole.VIEWER)

        result = await accept.handle(c.AcceptInvitationCommand(NEW, token))
        assert (result.id, result.role) == (WS, WorkspaceRole.VIEWER)

        with pytest.raises(InvitationClosed):
            await accept.handle(c.AcceptInvitationCommand(NEW, token))

    async def test_is_for_one_address(self, accept, workspaces_uow, uow, email_sender):
        token = await _invite(workspaces_uow, email_sender)
        uow.users.seed(f.make_user(id=NEW, email="other@example.com"))

        with pytest.raises(InvitationForAnotherEmail):
            await accept.handle(c.AcceptInvitationCommand(NEW, token))

    async def test_expires(
        self, accept, workspaces_uow, email_sender, new_user, monkeypatch
    ):
        token = await _invite(workspaces_uow, email_sender)
        later = clock.now() + timedelta(days=7, seconds=1)
        monkeypatch.setattr(clock, "now", lambda: later)

        with pytest.raises(InvitationClosed):
            await accept.handle(c.AcceptInvitationCommand(NEW, token))

    async def test_inviting_again_replaces_the_first(
        self, accept, workspaces_uow, email_sender, new_user
    ):
        first = await _invite(workspaces_uow, email_sender)
        second = await _invite(workspaces_uow, email_sender)

        with pytest.raises(InvitationNotFound):
            await accept.handle(c.AcceptInvitationCommand(NEW, first))
        await accept.handle(c.AcceptInvitationCommand(NEW, second))

    async def test_never_lowers_a_role(
        self, accept, workspaces_uow, email_sender, new_user
    ):
        token = await _invite(workspaces_uow, email_sender, WorkspaceRole.VIEWER)
        workspace = await workspaces_uow.workspaces.get(WS)
        workspace.set_role(NEW, WorkspaceRole.ADMIN)

        result = await accept.handle(c.AcceptInvitationCommand(NEW, token))

        assert result.role is WorkspaceRole.ADMIN

    async def test_can_be_revoked(self, accept, workspaces_uow, email_sender, new_user):
        token = await _invite(workspaces_uow, email_sender)
        (invitation,) = await workspaces_uow.invitations.list_open(WS)
        revoke = RevokeInvitationCommandHandler(workspaces_uow)

        with pytest.raises(InvitationNotFound):
            await revoke.handle(c.RevokeInvitationCommand(f.STRANGER_ID, invitation.id))
        await revoke.handle(c.RevokeInvitationCommand(ADMIN, invitation.id))

        with pytest.raises(InvitationNotFound):
            await accept.handle(c.AcceptInvitationCommand(NEW, token))
