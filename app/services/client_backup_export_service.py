from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.repositories import client_backup_repo
from app.schemas.client_backup_schema import BackupFormat
from app.services import client_backup_format


def export_client_backup(
    database_session: Session,
    client_id: int,
    backup_format: BackupFormat,
) -> bytes:
    try:
        backup = client_backup_repo.find_by_client_id(database_session, client_id)
        if backup is not None:
            client_backup_format.check_unique_identifiers(backup)
    except client_backup_format.BackupFormatError as error:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={"message": str(error), "location": error.location, "locations": [error.location]},
        ) from error
    except ValidationError as error:
        locations = []
        for validation_error in error.errors(include_input=False, include_context=False, include_url=False):
            location = client_backup_format.validation_location(validation_error["loc"])
            locations.append(location)

        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={
                "message": "La ficha contiene datos que no se podrían restaurar.",
                "location": locations[0],
                "locations": locations,
            },
        ) from error
    finally:
        database_session.rollback()

    if backup is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cliente no encontrado",
        )

    if backup_format == "csv":
        return client_backup_format.to_csv(backup)

    return client_backup_format.to_json(backup)
