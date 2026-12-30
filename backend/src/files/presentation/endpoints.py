from fastapi import APIRouter, UploadFile

from files.application.commands import UploadFileCommand
from files.presentation import providers, schemas
from shared.domain.storage import MediaKey
from users.presentation.security import AdminDep

router = APIRouter(prefix="/files", tags=["Files"])


@router.put("/{key:path}", response_model=schemas.UploadedFileResponse)
async def upload_file(
    key: str,
    file: UploadFile,
    _: AdminDep,
    handler: providers.UploadFileCommandHandlerDep,
):
    result = await handler.handle(
        UploadFileCommand(
            key=MediaKey(key),
            data=await file.read(),
            content_type=file.content_type or "application/octet-stream",
        )
    )
    return schemas.UploadedFileResponse.from_dto(result)
