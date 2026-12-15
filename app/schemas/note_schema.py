from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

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
    description: NoteDescription = Field(default=None)
    project_id: int = Field(default=None, gt=0)
    content: NonBlankText = Field(
        default=None,
        description=(
            f"Máximo {NOTE_CONTENT_MAX_LENGTH} caracteres "
            "salvo que se reenvíe el contenido original sin cambios."
        ),
    )


class NoteRead(NoteBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
