from pydantic import BaseModel, Field, ConfigDict

from app.models.repository import RepositoryType
from app.utils.url_types import HttpUrlString


class RepositoryBase(BaseModel):
    type: RepositoryType
    url: str
    project_id: int = Field(gt=0)


class RepositoryCreate(RepositoryBase):
    url: HttpUrlString


class RepositoryUpdate(BaseModel):
    type: RepositoryType | None = Field(
        default=None
    )
    url: HttpUrlString = Field(default=None)
    project_id: int | None = Field(
        default=None,
        gt=0
    )


class RepositoryRead(RepositoryBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
