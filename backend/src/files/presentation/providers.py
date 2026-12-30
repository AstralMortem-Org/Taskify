from typing import Annotated

from fastapi import Depends

from files.application.handlers import UploadFileCommandHandler
from shared.presentation.http.wiring import StorageDep


async def upload_file_command_handler(storage: StorageDep):
    return UploadFileCommandHandler(storage)


UploadFileCommandHandlerDep = Annotated[
    UploadFileCommandHandler, Depends(upload_file_command_handler)
]
