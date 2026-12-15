from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.text_types import NonBlankText


NOTE_CONTENT_MAX_LENGTH = 6000
NoteDescription = Annotated[NonBlankText, Field(min_length=1, max_length=255)]
NoteContent = Annotated[NonBlankText, Field(min_length=1, max_length=NOTE_CONTENT_MAX_LENGTH)]


class NoteBase(BaseModel):
    description: str = Field(
        min_length=1,
        max_length=255,
    )
    project_id: int = Field(gt=0)

    content: str = Field(min_length=1)


class NoteCreate(NoteBase):
    description: NoteDescription
    content: NoteContent


class NoteUpdate(BaseModel):
    description: NoteDescription | None = None
    project_id: int | None = Field(
        default=None,
        gt=0
    )
    content: NonBlankText | None = Field(
        default=None,
        description=(
            f"Máximo {NOTE_CONTENT_MAX_LENGTH} caracteres "
            "salvo que se reenvíe el contenido original sin cambios."
        ),
    )

    @field_validator("description", "project_id", "content")
    @classmethod
    def validate_required_fields(cls, value: str | int | None) -> str | int:
        if value is None:
            raise ValueError("El campo no puede ser nulo.")
        return value


class NoteRead(NoteBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
