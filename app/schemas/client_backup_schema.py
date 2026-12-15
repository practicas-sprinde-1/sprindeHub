from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictInt

from app.models.environment import EnvironmentType
from app.models.repository import RepositoryType
from app.schemas.client_schema import ClientCreate
from app.schemas.note_schema import NoteDescription
from app.schemas.project_schema import (
    CommandInProjectCreate,
    DomainInProjectCreate,
    EnvironmentInProjectCreate,
    LinkInProjectCreate,
    ProjectName,
    RepositoryInProjectCreate,
    ServiceInProjectCreate,
)
from app.schemas.tag_schema import IpAddress, MacAddress, TagBrand, TagModel, TagType
from app.utils.text_types import NonBlankText

# Versiones de los formatos de copia de seguridad.
JSON_BACKUP_SCHEMA_VERSION = 1
CSV_BACKUP_SCHEMA_VERSION = 1
MYSQL_TEXT_MAX_BYTES = 65_535

BackupFormat = Literal["json", "csv"]

BackupIdentifier = StrictInt

PROJECT_RESOURCE_COLLECTIONS = {
    "environment": "environments",
    "repository": "repositories",
    "domain": "domains",
    "link": "links",
    "service": "services",
    "command": "commands",
    "note": "notes",
}


def _validate_mysql_text(value: str) -> str:
    if len(value.encode("utf-8")) > MYSQL_TEXT_MAX_BYTES:
        raise ValueError(f"El texto admite como máximo {MYSQL_TEXT_MAX_BYTES} bytes en UTF-8.")
    return value


class BackupRecord(BaseModel):
    # Rechaza los campos adicionales y la conversión automática de tipos.
    model_config = ConfigDict(from_attributes=True, extra="forbid", strict=True)
    id: BackupIdentifier


class BackupClientDetails(ClientCreate, BackupRecord):
    # La copia exige la clave cif incluso si su valor es null.
    cif: str | None = Field(max_length=120)
    is_active: bool


class BackupTag(BackupRecord):
    tag_type: TagType
    brand: TagBrand
    model: TagModel
    mac: MacAddress | None
    ip: IpAddress | None


class BackupEnvironment(EnvironmentInProjectCreate, BackupRecord):
    type: EnvironmentType = Field(strict=False)


class BackupRepository(RepositoryInProjectCreate, BackupRecord):
    type: RepositoryType = Field(strict=False)


class BackupDomain(DomainInProjectCreate, BackupRecord):
    pass


class BackupLink(LinkInProjectCreate, BackupRecord):
    pass


class BackupService(ServiceInProjectCreate, BackupRecord):
    pass


class BackupCommand(CommandInProjectCreate, BackupRecord):
    pass


class BackupNote(BackupRecord):
    description: NoteDescription
    content: Annotated[NonBlankText, AfterValidator(_validate_mysql_text)]


class BackupProject(BackupRecord):
    name: ProjectName
    description: Annotated[str, AfterValidator(_validate_mysql_text)] | None = None
    is_active: bool
    environments: list[BackupEnvironment]
    repositories: list[BackupRepository]
    domains: list[BackupDomain]
    links: list[BackupLink]
    services: list[BackupService]
    commands: list[BackupCommand]
    notes: list[BackupNote]


class ClientBackup(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: int = Field(ge=JSON_BACKUP_SCHEMA_VERSION, le=JSON_BACKUP_SCHEMA_VERSION)
    client: BackupClientDetails
    tags: list[BackupTag]
    projects: list[BackupProject]


class BackupImportResult(BaseModel):
    client_id: int
    created: int = 0
    updated: int = 0
    deleted: int = 0
    linked: int = 0


class UnassignedBackupProject(BaseModel):
    id: int
    name: str


class BackupImportError(BaseModel):
    code: str
    message: str
    location: str | None = None
    projects: list[UnassignedBackupProject] | None = None
