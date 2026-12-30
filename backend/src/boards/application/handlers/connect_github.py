from boards.application import access
from boards.application.commands import ConnectGitHubCommand
from boards.application.ports.secrets import ISecrets
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import GitHubConnectionResultDTO
from boards.domain.entities import GitHubConnection
from boards.domain.enums import BoardRight
from boards.domain.ids import GitHubConnectionID
from shared.application.handlers import CommandHandler


class ConnectGitHubCommandHandler(
    CommandHandler[ConnectGitHubCommand, GitHubConnectionResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork, secrets: ISecrets):
        self._uow = uow
        self._secrets = secrets

    async def handle(self, cmd: ConnectGitHubCommand) -> GitHubConnectionResultDTO:
        """Again: the old connection, with its secret, stops working."""
        async with self._uow:
            board = await access.get_board(
                self._uow, cmd.board_id, cmd.user_id, BoardRight.MANAGE
            )
            await self._uow.boards.lock(board.id)
            old = await self._uow.github.get_by_board(board.id)
            if old:
                await self._uow.github.delete(old)
                await self._uow.flush()  # a board has one connection
            connection = GitHubConnection(
                id=GitHubConnectionID(), board_id=board.id, created_by_id=cmd.user_id
            )
            await self._uow.github.add(connection)
            await self._uow.commit()
        return GitHubConnectionResultDTO(
            connection.id, self._secrets.derive("github", connection.id.value)
        )
