import re
from ipaddress import ip_address
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.utils.text_types import NonBlankText


def validate_mac(value: str) -> str:
    if not re.fullmatch(r"[0-9a-fA-F]{2}([:-])(?:[0-9a-fA-F]{2}\1){4}[0-9a-fA-F]{2}", value):
        raise ValueError("Introduce una dirección MAC válida (por ejemplo, 00:11:22:33:44:55).")
    return value.replace("-", ":").upper()


def validate_ip(value: str) -> str:
    try:
        if "%" in value:
            raise ValueError
        return ip_address(value).compressed
    except ValueError:
        raise ValueError("Introduce una dirección IPv4 o IPv6 válida.") from None


MacAddress = Annotated[str, Field(max_length=255), AfterValidator(validate_mac)]
IpAddress = Annotated[str, Field(max_length=255), AfterValidator(validate_ip)]
TagType = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]
TagBrand = Annotated[NonBlankText, Field(min_length=1, max_length=50)]
TagModel = Annotated[NonBlankText, Field(min_length=1, max_length=100)]


class TagBase(BaseModel):
    tag_type: str = Field(min_length=1, max_length=50)
    brand: str = Field(min_length=1, max_length=50)
    model: str = Field(min_length=1, max_length=100)
    client_id: int = Field(gt=0)
    mac: str | None = Field(default=None, max_length=255)
    ip: str | None = Field(default=None, max_length=255)


class TagCreate(TagBase):
    tag_type: TagType
    brand: TagBrand
    model: TagModel
    mac: MacAddress | None = None
    ip: IpAddress | None = None


class TagUpdate(BaseModel):
    tag_type: TagType = Field(default=None)
    brand: TagBrand = Field(default=None)
    model: TagModel = Field(default=None)
    mac: MacAddress | None = None
    ip: IpAddress | None = None


class TagRead(TagBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
