from collections import defaultdict
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.models.client import Client
from app.models.command import Command
from app.models.domain import Domain
from app.models.environment import Environment
from app.models.link import Link
from app.models.note import Note
from app.models.project import Project
from app.models.repository import Repository
from app.models.service import Service
from app.models.tag import Tag
from app.security.models.log_model import ActionType, EntityType, Log
from app.security.schemas.log_schema import LogPage, LogPageItem, LogRead


_ENTITY_TEXT_VALUE = {
    EntityType.CLIENT: (Client, "name"),
    EntityType.TAG: (Tag, ("tag_type", "brand", "model", "mac", "ip")),
    EntityType.COMMAND: (Command, "name"),
    EntityType.DOMAIN: (Domain, "url"),
    EntityType.ENVIRONMENT: (Environment, "url"),
    EntityType.LINK: (Link, "title"),
    EntityType.NOTE: (Note, "description"),
    EntityType.PROJECT: (Project, "name"),
    EntityType.REPOSITORY: (Repository, "url"),
    EntityType.SERVICE: (Service, "name"),
}


def find_entity_text(db: Session, entity_id: int, entity_type: EntityType) -> object:
    entity_model, field_names = _ENTITY_TEXT_VALUE[entity_type]

    # Conserva el texto de la entidad antes de que se ejecute un borrado pendiente.
    with db.no_autoflush:
        entity = db.get(entity_model, entity_id)

    if entity is None:
        return ""
    if isinstance(field_names, tuple):
        return " ".join(
            str(value) for field in field_names
            if (value := getattr(entity, field, None)) is not None
        )
    return getattr(entity, field_names, "")


def _username_for_exact_match(db: Session):
    dialect = db.get_bind().dialect
    if dialect.name == "mariadb" or getattr(dialect, "is_mariadb", False):
        return Log.username.collate("utf8mb4_nopad_bin")
    if dialect.name == "mysql":
        # Esta intercalación distingue tildes, mayúsculas y espacios finales.
        return Log.username.collate("utf8mb4_0900_bin")
    return Log.username


def _filter_by_search(
        statement: Select,
        search: str | None,
) -> Select:
    search_term = search.strip() if search is not None else ""
    if search_term:
        pattern = f"%{search_term}%"
        username_matches_search = Log.username.ilike(pattern)
        log_text_matches_search = Log.search_text.ilike(pattern)
        statement = statement.where(or_(username_matches_search, log_text_matches_search))

    return statement


def find_all_list(
        db: Session,
        offset: int = 0,
        limit: int = 20,
        search: str | None = None,
) -> list[Log]:
    statement = _filter_by_search(select(Log), search)
    statement = (
        statement
        .order_by(Log.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def find_actor_usernames(db: Session) -> list[str]:
    username = _username_for_exact_match(db)
    statement = (
        select(username)
        .where(username != "")
        .distinct()
        .order_by(username)
    )
    return list(db.scalars(statement).all())


def _apply_list_filters(
        db: Session,
        statement: Select,
        start_datetime_utc: datetime | None,
        end_datetime_utc: datetime | None,
        action: ActionType | None,
        username: str | None,
        affected_entity: EntityType | None,
        search: str | None,
) -> Select:
    if start_datetime_utc is not None:
        statement = statement.where(Log.created_at >= start_datetime_utc)
    if end_datetime_utc is not None:
        statement = statement.where(Log.created_at < end_datetime_utc)
    if action is not None:
        statement = statement.where(Log.action == action)
    if affected_entity is not None:
        statement = statement.where(Log.affected_entity == affected_entity)
    if username is not None:
        statement = statement.where(_username_for_exact_match(db) == username)

    return _filter_by_search(statement, search)


def _find_existing_entity_ids(db: Session, logs: list[Log]) -> dict[EntityType, set[int]]:
    ids_by_type: dict[EntityType, set[int]] = defaultdict(set)
    for log in logs:
        ids_by_type[log.affected_entity].add(log.affected_entity_id)

    existing_ids_by_type = {}
    for entity_type, entity_ids in ids_by_type.items():
        entity_model, _ = _ENTITY_TEXT_VALUE[entity_type]
        statement = select(entity_model.id).where(entity_model.id.in_(entity_ids))
        existing_ids_by_type[entity_type] = set(db.scalars(statement))

    return existing_ids_by_type


def _find_all(
        db: Session,
        offset: int,
        limit: int,
        start_datetime_utc: datetime | None,
        end_datetime_utc: datetime | None,
        action: ActionType | None,
        username: str | None,
        affected_entity: EntityType | None,
        search: str | None,
) -> LogPage:
    total_statement = select(func.count(Log.id))
    total_statement = _apply_list_filters(
        db,
        total_statement,
        start_datetime_utc=start_datetime_utc,
        end_datetime_utc=end_datetime_utc,
        action=action,
        username=username,
        affected_entity=affected_entity,
        search=search,
    )
    total = db.scalar(total_statement) or 0

    logs = []
    if offset < total:
        statement = select(Log)
        statement = _apply_list_filters(
            db,
            statement,
            start_datetime_utc=start_datetime_utc,
            end_datetime_utc=end_datetime_utc,
            action=action,
            username=username,
            affected_entity=affected_entity,
            search=search,
        )
        statement = statement.order_by(Log.created_at.desc(), Log.id.desc())
        statement = statement.offset(offset)
        statement = statement.limit(limit)
        logs = list(db.scalars(statement).all())

    existing_ids_by_type = _find_existing_entity_ids(db, logs)
    items = []
    for log in logs:
        log_read = LogRead.model_validate(log)
        items.append(LogPageItem(
            **log_read.model_dump(),
            entity_exists=log.affected_entity_id in existing_ids_by_type[log.affected_entity],
        ))

    return LogPage(items=items, total=total, offset=offset, limit=limit)


def find_all(
        db: Session,
        offset: int = 0,
        limit: int = 20,
        search: str | None = None,
        start_datetime_utc: datetime | None = None,
        end_datetime_utc: datetime | None = None,
        action: ActionType | None = None,
        username: str | None = None,
        affected_entity: EntityType | None = None,
) -> LogPage:
    return _find_all(
        db,
        offset=offset,
        limit=limit,
        start_datetime_utc=start_datetime_utc,
        end_datetime_utc=end_datetime_utc,
        action=action,
        username=username,
        affected_entity=affected_entity,
        search=search,
    )


def find_all_by_users(
        db: Session,
        user_id: int,
        offset: int = 0,
        limit: int = 20,
) -> list[Log]:
    statement = (
        select(Log)
        .where(Log.user_id == user_id)
        .order_by(Log.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def find_all_by_entity(
        db: Session,
        entity_id: int,
        affected_entity: EntityType,
        offset: int = 0,
        limit: int = 20,
) -> list[Log]:
    statement = (
        select(Log)
        .where(Log.affected_entity_id == entity_id, Log.affected_entity == affected_entity)
        .order_by(Log.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def find_by_id(
        db: Session,
        log_id: int,
) -> Log | None:
    return db.get(Log, log_id)


def save(
        db: Session,
        log: Log,
) -> Log:
    db.add(log)
    db.flush()
    return log
