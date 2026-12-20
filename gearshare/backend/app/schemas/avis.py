from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AvisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Entier de 1 à 5 : 4.5 ou 6 sont refusés (422) avant même d'atteindre le service.
    note: int = Field(ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)


class AvisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reservation_id: int
    cible: Literal["objet", "emprunteur"]
    note: int
    commentaire: str | None
    created_at: datetime
