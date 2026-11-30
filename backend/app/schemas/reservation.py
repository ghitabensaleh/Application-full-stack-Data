from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
    # TODO séance 5 : l'emprunteur sera l'utilisateur connecté, pas un champ du corps.
    borrower_id: int = Field(ge=1)
    date_debut: date
    date_fin: date

    # Validation croisée : elle porte sur deux champs, donc pas exprimable avec un simple Field.
    # La ValueError est transformée par FastAPI en réponse 422.
    @model_validator(mode="after")
    def check_dates(self):
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    """Corps du PATCH. Seule transition autorisée par le client : l'annulation."""

    model_config = ConfigDict(extra="forbid")

    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
