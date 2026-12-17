from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.user import OwnerRead


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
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
    """Corps du PATCH. Transitions autorisées au client : l'annulation et la clôture."""

    model_config = ConfigDict(extra="forbid")

    statut: Literal["annulee", "terminee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]


class ItemResume(BaseModel):
    """L'objet d'une réservation, réduit à ce que l'historique affiche."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str


class ReservationHistoriqueRead(BaseModel):
    """Une ligne d'historique : la réservation, son objet et son emprunteur (nom affiché
    seulement, jamais l'email)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    item: ItemResume
    emprunteur: OwnerRead = Field(validation_alias="borrower")
