from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.note import Note
from app.repositories import note_repo
from app.schemas.note_schema import NOTE_CONTENT_MAX_LENGTH, NoteCreate, NoteUpdate
from app.security.models.log_model import ActionType, EntityType
from app.security.models.user_model import User
from app.security.services import log_service
from app.services import project_service


def _register_note_log(
        db: Session,
        user_id: int,
        action: ActionType,
        note_id: int,
) -> None:
    log_service.register_log(
        db=db,
        user_id=user_id,
        action=action,
        affected_entity=EntityType.NOTE,
        affected_entity_id=note_id,
    )


def _commit_and_refresh_note(db: Session, note: Note) -> Note:
    try:
        db.commit()
        db.refresh(note)
        return note
    except Exception:
        db.rollback()
        raise


def get_note(
        db: Session,
        note_id: int
) -> Note:
    note = note_repo.find_by_id(db, note_id)
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nota no encontrado"
        )
    return note


def get_notes_by_id_project(
        db: Session,
        project_id: int,
        offset: int,
        limit: int

) -> list[Note]:
    notes = note_repo.find_by_project_id(db, project_id, offset, limit)
    return notes


def get_notes(
        db: Session,
        offset: int,
        limit: int
) -> list[Note]:
    return note_repo.find_all(db, offset, limit)


def get_notes_by_users(
        db: Session,
        user_id: int,
        offset: int,
        limit: int
) -> list[Note]:
    return note_repo.find_all_by_users(db, user_id, offset, limit)


def create_note(
        db: Session,
        data: NoteCreate,
        current_user: User
) -> Note:
    project = project_service.get_active_project(db, data.project_id)

    note = Note(
        description=data.description,
        project_id=project.id,
        content=data.content
    )
    try:
        note_repo.save(db, note)

        _register_note_log(db, current_user.id, ActionType.CREATE, note.id)
        return _commit_and_refresh_note(db, note)
    except Exception:
        db.rollback()
        raise


def update_note(
        db: Session,
        note_id: int,
        data: NoteUpdate,
        current_user: User
) -> Note:
    note = get_note(db, note_id)

    updates = data.model_dump(exclude_unset=True)

    content = updates.get("content")
    if (
        content is not None
        and content != note.content
        and len(content) > NOTE_CONTENT_MAX_LENGTH
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "El contenido nuevo de la nota admite como máximo "
                f"{NOTE_CONTENT_MAX_LENGTH} caracteres."
            ),
        )

    if "project_id" in updates:
        project_service.get_active_project(db, updates["project_id"])

    for field, value in updates.items():
        setattr(note, field, value)

    try:
        note_repo.save(db, note)

        _register_note_log(db, current_user.id, ActionType.UPDATE, note.id)
        return _commit_and_refresh_note(db, note)
    except Exception:
        db.rollback()
        raise


def delete_note(
        db: Session,
        note_id: int,
        current_user: User
) -> str:
    note = get_note(db, note_id)
    description_project = note.project.description

    try:
        note_repo.delete(db, note)

        _register_note_log(db, current_user.id, ActionType.DELETE, note.id)
        db.commit()
        return f"La nota del proyecto {description_project} ha sido borrada correctamente"

    except Exception:
        db.rollback()
        raise
