from typing import Annotated

from pydantic import AfterValidator, AnyHttpUrl, Field, TypeAdapter


_http_url_adapter = TypeAdapter(AnyHttpUrl)


def _validate_http_url(value: str) -> str:
    _http_url_adapter.validate_python(value, strict=True)
    # Conserva el texto original de la URL al guardarla.
    return value


HttpUrlString = Annotated[
    str,
    Field(min_length=1, max_length=255),
    AfterValidator(_validate_http_url),
]
