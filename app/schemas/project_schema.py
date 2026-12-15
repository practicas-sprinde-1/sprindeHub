from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.models.environment import EnvironmentType
from app.models.repository import RepositoryType
from app.schemas.client_schema import ClientRead, ClientCreate
from app.schemas.command_schema import CommandRead, CommandText
from app.schemas.domain_schema import DomainRead
from app.schemas.environment_schema import EnvironmentRead
from app.schemas.link_schema import LinkRead, LinkTitle
from app.schemas.note_schema import NoteContent, NoteDescription, NoteRead
from app.schemas.repository_schema import RepositoryRead
from app.schemas.service_schema import ServiceName, ServiceRead
from app.utils.url_types import HttpUrlString


PROJECT_DESCRIPTION_MAX_LENGTH = 500
ProjectName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]


class ProjectBase(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=120,
    )

    description: str | None = None

    client_id: int | None = Field(default=None, gt=0)


class ProjectCreate(ProjectBase):
    name: ProjectName
    description: str | None = Field(default=None, max_length=PROJECT_DESCRIPTION_MAX_LENGTH)


class ProjectUpdate(BaseModel):
    name: ProjectName | None = None

    description: str | None = Field(
        default=None,
        description=(
            f"Máximo {PROJECT_DESCRIPTION_MAX_LENGTH} caracteres "
            "salvo que se reenvíe la descripción original sin cambios."
        ),
    )
    client_id: int | None = Field(
        default=None,
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("El nombre no puede ser nulo.")
        return value


class ProjectRead(ProjectBase):
    id: int
    is_active: bool
    is_favorite: bool

    model_config = ConfigDict(
        from_attributes=True
    )


class ProjectLightRead(BaseModel):
    id: int
    name: str
    is_favorite: bool = False

    model_config = ConfigDict(from_attributes=True)


class ClientTableRead(BaseModel):
    id: int
    name: str
    is_favorite: bool = False

    model_config = ConfigDict(from_attributes=True)


class EnvironmentTableRead(BaseModel):
    id: int
    type: EnvironmentType
    url: str

    model_config = ConfigDict(from_attributes=True)


class RepositoryTableRead(BaseModel):
    id: int
    type: RepositoryType
    url: str

    model_config = ConfigDict(from_attributes=True)


class ServiceTableRead(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class DomainTableRead(BaseModel):
    id: int
    url: str

    model_config = ConfigDict(from_attributes=True)


class ProjectTableRead(BaseModel):
    id: int
    name: str
    is_favorite: bool = False
    client: ClientTableRead | None
    environments: list[EnvironmentTableRead]
    repositories: list[RepositoryTableRead]
    services: list[ServiceTableRead]
    domains: list[DomainTableRead]
    commands_count: int
    links_count: int
    notes_count: int

    model_config = ConfigDict(from_attributes=True)


class PaginatedProjectTableRead(BaseModel):
    items: list[ProjectTableRead]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)


class ProjectDetailRead(ProjectRead):
    client: ClientRead | None
    environments: list[EnvironmentRead]
    repositories: list[RepositoryRead]
    domains: list[DomainRead]
    links: list[LinkRead]
    services: list[ServiceRead]
    commands: list[CommandRead]
    notes: list[NoteRead]


class EnvironmentInProjectCreate(BaseModel):
    type: EnvironmentType
    url: HttpUrlString


class RepositoryInProjectCreate(BaseModel):
    type: RepositoryType
    url: HttpUrlString


class ServiceInProjectCreate(BaseModel):
    name: ServiceName


class DomainInProjectCreate(BaseModel):
    url: HttpUrlString


class CommandInProjectCreate(BaseModel):
    name: CommandText
    instruction: CommandText


class LinkInProjectCreate(BaseModel):
    title: LinkTitle
    url: HttpUrlString


class NoteInProjectCreate(BaseModel):
    description: NoteDescription
    content: NoteContent


class ProjectFullCreate(ProjectCreate):
    is_active: bool = True

    client_id: int | None = None
    client: ClientCreate | None = None
    #Uso default_factory=list para crear una lista nueva por cada tabla
    environments: list[EnvironmentInProjectCreate] = Field(default_factory=list)
    repositories: list[RepositoryInProjectCreate] = Field(default_factory=list)
    services: list[ServiceInProjectCreate] = Field(default_factory=list)
    domains: list[DomainInProjectCreate] = Field(default_factory=list)
    commands: list[CommandInProjectCreate] = Field(default_factory=list)
    links: list[LinkInProjectCreate] = Field(default_factory=list)
    notes: list[NoteInProjectCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_client(self):
        if self.client is not None and self.client_id is not None:
            raise ValueError(
                "Indica un cliente existente o los datos de un cliente nuevo, no ambos."
            )
        return self
