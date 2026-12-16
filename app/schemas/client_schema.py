from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from app.utils.text_types import NonBlankText


def _normalize_cif(value: object) -> object:
    if not isinstance(value, str):
        return value

    cif = value.strip()
    if cif == "":
        return None

    return cif


ClientCif = Annotated[
    str | None,
    Field(max_length=120),
    BeforeValidator(_normalize_cif),
]
ClientName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]
ClientPhone = Annotated[NonBlankText, Field(min_length=1, max_length=120)]


class ClientBase(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=120,
    )

    cif: str | None = Field(
        max_length=120,
        default=None,
    )

    phone: str = Field(
        min_length=1,
        max_length=120
    )


class ClientCreate(ClientBase):
    name: ClientName
    cif: ClientCif = None
    phone: ClientPhone


class ClientUpdate(BaseModel):
    name: ClientName = Field(default=None)
    cif: ClientCif = None
    phone: ClientPhone = Field(default=None)


class ClientRead(ClientBase):
    id: int
    is_active: bool
    is_favorite: bool

    # Permite crear el DTO desde un objeto con atributos
    # dto = ClientRead.model_validate(client_orm)
    model_config = ConfigDict(
        from_attributes=True
    )


class ClientLightRead(BaseModel):
    id: int
    name: str
    is_favorite: bool = False

    model_config = ConfigDict(from_attributes=True)


class PaginatedClientRead(BaseModel):
    items: list[ClientRead]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
