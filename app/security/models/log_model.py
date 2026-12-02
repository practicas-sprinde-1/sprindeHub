from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Enum as SqlEnum, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_class import Base


def utc_now_db() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ActionType(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class EntityType(str, Enum):
    CLIENT = "CLIENT"
    COMMAND = "COMMAND"
    DOMAIN = "DOMAIN"
    ENVIRONMENT = "ENVIRONMENT"
    LINK = "LINK"
    NOTE = "NOTE"
    PROJECT = "PROJECT"
    REPOSITORY = "REPOSITORY"
    SERVICE = "SERVICE"
    TAG = "TAG"


class Log(Base):
    __tablename__ = "logs"
    __table_args__ = (Index("user_id", "user_id"),)

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # El identificador del autor se conserva después de eliminar su cuenta.
    user_id: Mapped[int] = mapped_column(nullable=False)
    username: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[ActionType] = mapped_column(
        SqlEnum(ActionType, name="action_type"),
        nullable=False
    )
    affected_entity: Mapped[EntityType] = mapped_column(
        SqlEnum(EntityType, name="entity_type"),
        nullable=False
    )
    affected_entity_id: Mapped[int] = mapped_column(
        nullable=False,
    )
    search_text: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        server_default="",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now_db,
        nullable=False,
    )
