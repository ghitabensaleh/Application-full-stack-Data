import os
from typing import Annotated

from fastapi import Depends, Request

COOKIE_JETON = "access_token"
# Par défaut true : un oubli de configuration doit donner un cookie trop protégé, pas l'inverse.
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() == "true"


def get_token(request: Request) -> str | None:
    """Le jeton du navigateur, opaque pour le frontend : seul le backend juge de sa validité."""
    return request.cookies.get(COOKIE_JETON)


Token = Annotated[str | None, Depends(get_token)]
