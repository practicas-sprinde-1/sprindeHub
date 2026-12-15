from typing import Annotated

from pydantic import Field


# Exige algún carácter visible sin recortar la sangría ni los saltos de línea.
NonBlankText = Annotated[str, Field(pattern=r"\S")]
