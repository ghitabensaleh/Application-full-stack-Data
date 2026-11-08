from pydantic import BaseModel, ConfigDict, Field, field_validator


class ItemCreate(BaseModel):
    # extra="forbid" : un champ inconnu (ex. "couleur") renvoie un 422 au lieu d'être ignoré.
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: float = Field(gt=0)
    disponible: bool = True


class ItemUpdate(BaseModel):
    """Schéma du PATCH : tous les champs sont optionnels."""

    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: float | None = Field(default=None, gt=0)
    disponible: bool | None = None

    @field_validator("titre", "tarif_jour", "disponible")
    @classmethod
    def refuser_null_explicite(cls, v):
        # Le validateur ne tourne que si le champ est envoyé (pas sur la valeur par défaut) :
        # on refuse donc {"titre": null}, qui sinon effacerait un champ obligatoire.
        if v is None:
            raise ValueError("ce champ ne peut pas être null")
        return v


class ItemRead(BaseModel):
    id: int
    titre: str
    description: str | None
    tarif_jour: float
    disponible: bool
