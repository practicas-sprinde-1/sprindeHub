from datetime import date, datetime, time, timedelta, timezone as datetime_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.security.models.log_model import Log, ActionType, EntityType, utc_now_db
from app.security.models.user_model import User
from app.security.repositories import log_repo
from app.security.schemas.log_schema import LogPage


def _format_for_search(
        action: ActionType,
        entity_type: EntityType,
        created_at: datetime,
        entity_value: object,
) -> str:
    return f"{action.value} {entity_type.value} {created_at.isoformat(sep=' ')} {entity_value}"


def get_log(
        db: Session,
        log_id: int
) -> Log:
    log = log_repo.find_by_id(db, log_id)
    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Log no encontrado"
        )
    return log


def get_logs(
        db: Session,
        offset: int,
        limit: int,
        search: str | None = None,
) -> list[Log]:
    return log_repo.find_all_list(db, offset, limit, search)


def get_log_authors(db: Session) -> list[str]:
    return log_repo.find_actor_usernames(db)


def _parse_timezone(timezone_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Zona horaria inválida. Usa un identificador IANA como Europe/Madrid o UTC.",
        ) from exc


def _local_midnight_to_utc(local_date: date, zone: ZoneInfo) -> datetime:
    local_midnight = datetime.combine(local_date, time.min, tzinfo=zone)

    # Con un desfase positivo, la primera medianoche del año 1 caería en el año 0 en UTC.
    if local_date == date.min and local_midnight.utcoffset() > timedelta(0):
        return datetime.min

    midnight_utc = local_midnight.astimezone(datetime_timezone.utc)
    # Log.created_at se guarda en UTC sin información de zona horaria.
    return midnight_utc.replace(tzinfo=None)


def get_logs_page(
        db: Session,
        *,
        offset: int,
        limit: int,
        start_date: date | None = None,
        end_date: date | None = None,
        timezone: str = "UTC",
        action: ActionType | None = None,
        username: str | None = None,
        affected_entity: EntityType | None = None,
        search: str | None = None,
) -> LogPage:
    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="start_date debe ser anterior o igual a end_date.",
            )

    zone = _parse_timezone(timezone)

    start_datetime_utc = None
    if start_date is not None:
        start_datetime_utc = _local_midnight_to_utc(start_date, zone)

    end_datetime_utc = None
    if end_date is not None and end_date < date.max:
        # El día local puede durar 23 o 25 horas al cambiar de horario.
        next_local_date = end_date + timedelta(days=1)
        end_datetime_utc = _local_midnight_to_utc(next_local_date, zone)

    return log_repo.find_all(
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


def get_logs_by_users(
        db: Session,
        user_id: int,
        offset: int = 0,
        limit: int = 100
) -> list[Log]:
    return log_repo.find_all_by_users(db, user_id, offset, limit)


def get_logs_by_entity(
        db: Session,
        entity_id: int,
        affected_entity: EntityType,
        offset: int,
        limit: int
) -> list[Log]:
    return log_repo.find_all_by_entity(db, entity_id, affected_entity, offset, limit)


def register_log(
        db: Session,
        user_id: int,
        action: ActionType,
        affected_entity_id: int,
        affected_entity: EntityType,

) -> Log:
    with db.no_autoflush:
        username = db.get_one(User, user_id).username

    created_at = utc_now_db()
    entity_value = log_repo.find_entity_text(
        db,
        affected_entity_id,
        affected_entity,
    )
    search_text = _format_for_search(
        action,
        affected_entity,
        created_at,
        entity_value,
    )

    log = Log(
        user_id=user_id,
        username=username,
        action=action,
        affected_entity=affected_entity,
        affected_entity_id=affected_entity_id,
        search_text=search_text,
        created_at=created_at,
    )
    return log_repo.save(db, log)
