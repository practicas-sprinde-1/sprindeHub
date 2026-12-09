from pydantic import BaseModel, Field, ConfigDict

from app.models.environment import EnvironmentType
from app.utils.url_types import HttpUrlString


class EnvironmentBase(BaseModel):
    type: EnvironmentType
    url: str
    project_id: int = Field(gt=0)


class EnvironmentCreate(EnvironmentBase):
    url: HttpUrlString


class EnvironmentUpdate(BaseModel):
    type: EnvironmentType | None = Field(
        default=None
    )
    url: HttpUrlString = Field(default=None)
    project_id: int | None = Field(
        default=None,
        gt=0
    )


class EnvironmentRead(EnvironmentBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
