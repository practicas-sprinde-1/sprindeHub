from typing import Annotated

from pydantic import BaseModel, Field, ConfigDict

from app.utils.text_types import NonBlankText
from app.utils.url_types import HttpUrlString


LinkTitle = Annotated[NonBlankText, Field(min_length=1, max_length=255)]


class LinkBase(BaseModel):
    url: str
    project_id: int = Field(gt=0)

    title: str = Field(
        min_length=1,
        max_length=255,
    )


class LinkCreate(LinkBase):
    url: HttpUrlString
    title: LinkTitle


class LinkUpdate(BaseModel):
    url: HttpUrlString = Field(default=None)
    project_id: int | None = Field(
        default=None,
        gt=0
    )
    title: LinkTitle | None = None


class LinkRead(LinkBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
