from typing import Annotated

from pydantic import BaseModel, Field, ConfigDict

from app.utils.text_types import NonBlankText


CommandText = Annotated[NonBlankText, Field(min_length=1, max_length=255)]


class CommandBase(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=255,
    )
    project_id: int = Field(gt=0)

    instruction: str = Field(
        min_length=1,
        max_length=255,
    )


class CommandCreate(CommandBase):
    name: CommandText
    instruction: CommandText


class CommandUpdate(BaseModel):
    name: CommandText | None = None
    project_id: int | None = Field(
        default=None,
        gt=0
    )
    instruction: CommandText | None = None


class CommandRead(CommandBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
