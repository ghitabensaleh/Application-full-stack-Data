from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import OwnerRead


class ItemCreate(BaseModel):
    # extra="forbid" : un champ inconnu (ex. "couleur") renvoie un 422 au lieu d'être ignoré.
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    # max_digits/decimal_places : les bornes de la colonne NUMERIC(8, 2).
    tarif_jour: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    disponible: bool = True


class ItemReplace(BaseModel):
    """Corps du PUT : tous les champs modifiables, sans le propriétaire (on ne change pas de
    propriétaire en remplaçant un item)."""

    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    disponible: bool = True


class ItemUpdate(BaseModel):
    """Schéma du PATCH : tous les champs sont optionnels."""

    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    disponible: bool | None = None

    @field_validator("titre", "tarif_jour", "disponible")
    @classmethod
    def refuser_null_explicite(cls, v):
        # Le validateur ne tourne que si le champ est envoyé : {"titre": null} est refusé,
        # sinon il écrirait NULL dans une colonne NOT NULL (erreur 500).
        if v is None:
            raise ValueError("ce champ ne peut pas être null")
        return v


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    owner: OwnerRead


class ItemDetail(ItemRead):
    """Lecture d'une annonce : l'item et sa réputation, calculée à la lecture."""

    note_moyenne: float | None  # arrondie à une décimale ; None tant qu'il n'y a aucun avis
    nb_avis: int
