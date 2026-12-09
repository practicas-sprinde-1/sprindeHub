from pydantic import BaseModel, Field, ConfigDict

from app.utils.url_types import HttpUrlString


class DomainBase(BaseModel):
    url: str
    project_id: int = Field(gt=0)


class DomainCreate(DomainBase):
    url: HttpUrlString


class DomainUpdate(BaseModel):
    url: HttpUrlString = Field(default=None)
    project_id: int | None = Field(
        default=None,
        gt=0
    )


class DomainRead(DomainBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
