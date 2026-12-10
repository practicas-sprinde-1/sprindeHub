from typing import Annotated

from pydantic import BaseModel, Field, ConfigDict

from app.utils.text_types import NonBlankText


ServiceName = Annotated[NonBlankText, Field(min_length=1, max_length=255)]


class ServiceBase(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=255,
    )
    project_id: int = Field(gt=0)


class ServiceCreate(ServiceBase):
    name: ServiceName


class ServiceUpdate(BaseModel):
    name: ServiceName | None = None
    project_id: int | None = Field(
        default=None,
        gt=0
    )


class ServiceRead(ServiceBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
