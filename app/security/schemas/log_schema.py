from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field, field_serializer

from app.security.models.log_model import EntityType, ActionType


def _parse_log_date(date_text: str) -> date:
    parsed_date = date.fromisoformat(date_text)
    formatted_date = parsed_date.isoformat()
    if date_text != formatted_date:
        raise ValueError("La fecha debe tener el formato YYYY-MM-DD.")

    return parsed_date


LogDate = Annotated[date, BeforeValidator(_parse_log_date)]


class LogRead(BaseModel):
    id: int
    user_id: int
    actor_username: str | None = Field(
        validation_alias=AliasChoices("actor_username", "username"),
    )
    action: ActionType
    affected_entity: EntityType
    affected_entity_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at", when_used="json")
    def serialize_created_at(self, value: datetime) -> datetime:
        if value.utcoffset() is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class LogPageItem(LogRead):
    entity_exists: bool


class LogPage(BaseModel):
    items: list[LogPageItem]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
