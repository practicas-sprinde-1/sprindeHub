from typing import Annotated

from pydantic import AfterValidator


def _validate_non_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("El campo no puede contener solo espacios en blanco.")
    return value


NonBlankText = Annotated[str, AfterValidator(_validate_non_blank)]
