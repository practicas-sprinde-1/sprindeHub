import json
from datetime import datetime, timezone
from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from starlette.datastructures import FormData, UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.database.dependency import DbSession
from app.models.client import Client
from app.repositories import client_backup_repo
from app.schemas.client_backup_schema import (
    BackupFormat,
    BackupImportError,
    BackupImportResult,
)
from app.security.dependencies import (
    AuthenticatedUserId,
    require_admin,
    require_client_access,
    require_modifier_role,
)
from app.security.models.user_model import User
from app.services import client_backup_export_service, client_backup_import_service


router = APIRouter(prefix="/clients")

ClientWithAccess = Annotated[Client, Depends(require_client_access)]
CurrentWriter = Annotated[User, Depends(require_modifier_role)]
CurrentAdmin = Annotated[User, Depends(require_admin)]
BackupForm = tuple[bytes, BackupFormat, frozenset[int]]

#Inicia una transacción de lectura
#para mantener persistencia de datos
#durante todo el proceso
def _start_backup_read_transaction(
    _authenticated_user_id: AuthenticatedUserId,
    database_session: DbSession,
) -> None:
    client_backup_repo.begin_backup_read_transaction(database_session)


def _create_backup_upload_error(
    status_code: int,
    code: str,
    message: str,
    location: str,
) -> HTTPException:
    error = BackupImportError(code=code, message=message, location=location)
    return HTTPException(
        status_code=status_code,
        detail=error.model_dump(exclude_none=True),
    )


def _create_invalid_confirmed_project_ids_error() -> HTTPException:
    return _create_backup_upload_error(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "invalid_confirmation",
        "Envía un único campo de texto con una lista JSON de identificadores enteros y únicos.",
        "confirmed_project_ids",
    )


def _get_confirmed_project_ids(form: FormData) -> frozenset[int]:
    confirmation_values = form.getlist("confirmed_project_ids")
    if not confirmation_values:
        return frozenset()

    confirmation_text_values = confirmation_values[0]
    if len(confirmation_values) > 1 or not isinstance(confirmation_text_values, str):
        raise _create_invalid_confirmed_project_ids_error()

    try:
        project_ids = json.loads(confirmation_text_values)
    except (ValueError, RecursionError) as error:
        raise _create_invalid_confirmed_project_ids_error() from error

    if not isinstance(project_ids, list):
        raise _create_invalid_confirmed_project_ids_error()

    confirmed_project_ids = set()
    for project_id in project_ids:
        # La comprobación exacta del tipo rechaza true y false en el JSON.
        if type(project_id) is not int or project_id in confirmed_project_ids:
            raise _create_invalid_confirmed_project_ids_error()
        confirmed_project_ids.add(project_id)

    return frozenset(confirmed_project_ids)


def _get_uploaded_file(form: FormData) -> UploadFile:
    if len(form.getlist("file")) > 1:
        raise _create_backup_upload_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "duplicate_file",
            "Envía un único campo file.",
            "file",
        )

    uploaded_file = form.get("file")
    if not isinstance(uploaded_file, UploadFile):
        raise _create_backup_upload_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "missing_file",
            "Falta el archivo de copia.",
            "file",
        )

    allowed_fields = {"file", "confirmed_project_ids"}
    for field_name in form:
        if field_name not in allowed_fields:
            raise _create_backup_upload_error(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "unexpected_field",
                "El formulario incluye un campo desconocido.",
                "form",
            )

    return uploaded_file


def _get_backup_format(filename: str | None) -> BackupFormat:
    extension = PurePath(filename or "").suffix.lower()
    if extension == ".json":
        return "json"
    if extension == ".csv":
        return "csv"
    raise _create_backup_upload_error(
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        "unsupported_file_format",
        "El archivo debe tener extensión .json o .csv.",
        "file",
    )


async def _read_backup_upload(
    request: Request,
    _authenticated_user_id: AuthenticatedUserId,
) -> BackupForm:
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type != "multipart/form-data":
        raise _create_backup_upload_error(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "unsupported_media_type",
            "Envía el archivo como multipart/form-data.",
            "file",
        )
    parser = MultiPartParser(
        headers=request.headers,
        stream=request.stream(),
        #Permite 2 para poder leer duplicados y poder emitir un error predefinido
        max_files=2,
        max_fields=2,
    )
    try:
        form = await parser.parse()
    except MultiPartException as error:
        raise _create_backup_upload_error(
            status.HTTP_400_BAD_REQUEST,
            "invalid_multipart",
            error.message,
            "form",
        ) from error

    try:
        #Devuelve el UploadFile
        uploaded_file = _get_uploaded_file(form)
        #Devuelve la extension .csv o .json
        backup_format = _get_backup_format(uploaded_file.filename)
        #Devuelve la lista de los proyectos confirmados sin clientes asignados previamente
        confirmed_project_ids = _get_confirmed_project_ids(form)
        #Devuelve el cliente completo en bytes
        content = await uploaded_file.read()
    finally:
        await form.close()

    return content, backup_format, confirmed_project_ids


@router.get(
    "/{client_id}/backup",
    #Sirve para que todas las consultas que haga el metodo a la base de datos
    #tengan la misma versión de los datos.
    dependencies=[Depends(_start_backup_read_transaction)],
)
def download_client_backup(
    database_session: DbSession,
    accessible_client: ClientWithAccess,
    backup_format: Annotated[BackupFormat, Query(alias="format")],
) -> Response:
    client_id = accessible_client.id
    content = client_backup_export_service.export_client_backup(
        database_session,
        client_id,
        backup_format,
    )

    timestamp = datetime.now(timezone.utc).strftime("%d-%m-%Y")
    filename = f"client-{client_id}-backup-{timestamp}.{backup_format}"
    if backup_format == "csv":
        media_type = "text/csv"
    else:
        media_type = "application/json"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/{client_id}/backup/import")
def restore_client_backup(
    upload: Annotated[BackupForm, Depends(_read_backup_upload)],
    current_user: CurrentWriter,
    accessible_client: ClientWithAccess,
    database_session: DbSession,
) -> BackupImportResult:
    content, backup_format, confirmed_project_ids = upload
    return client_backup_import_service.import_client_backup(
        database_session,
        user_id=current_user.id,
        content=content,
        backup_format=backup_format,
        destination_client_id=accessible_client.id,
        confirmed_project_ids=confirmed_project_ids,
    )


@router.post("/backup/import", status_code=status.HTTP_201_CREATED)
def create_client_from_backup(
    upload: Annotated[BackupForm, Depends(_read_backup_upload)],
    administrator: CurrentAdmin,
    database_session: DbSession,
) -> BackupImportResult:
    content, backup_format, confirmed_project_ids = upload
    return client_backup_import_service.import_client_backup(
        database_session,
        user_id=administrator.id,
        content=content,
        backup_format=backup_format,
        confirmed_project_ids=confirmed_project_ids,
    )
