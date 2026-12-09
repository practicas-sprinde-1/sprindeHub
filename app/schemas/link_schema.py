from pydantic import BaseModel, Field, ConfigDict

from app.utils.url_types import HttpUrlString


class LinkBase(BaseModel):
    url: str
    project_id: int = Field(gt=0)

    title: str = Field(
        min_length=1,
        max_length=255,
    )


class LinkCreate(LinkBase):
    url: HttpUrlString


class LinkUpdate(BaseModel):
    url: HttpUrlString = Field(default=None)
    project_id: int | None = Field(
        default=None,
        gt=0
    )
    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )


class LinkRead(LinkBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
