from shared.application.handlers import CommandHandler
from workspaces.application import access
from workspaces.application.commands import SetTimeRulesCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import WorkspaceResultDTO


class SetTimeRulesCommandHandler(
    CommandHandler[SetTimeRulesCommand, WorkspaceResultDTO]
):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: SetTimeRulesCommand) -> WorkspaceResultDTO:
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, cmd.workspace_id, cmd.user_id
            )
            access.require_admin(workspace, cmd.user_id)
            workspace.set_time_rules(
                workday_minutes=cmd.workday_minutes,
                members_see_time=cmd.members_see_time,
            )
            await self._uow.workspaces.update(workspace)
            await self._uow.commit()
        return WorkspaceResultDTO.from_entity(workspace, cmd.user_id)
