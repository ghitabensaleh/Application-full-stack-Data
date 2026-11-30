from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    # Longueur plutôt que règles de composition (OWASP) ; max_length borne l'entrée.
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=2, max_length=80)


class UserRead(BaseModel):
    """Le compte, tel que son propriétaire le voit. Jamais de password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str


class OwnerRead(BaseModel):
    """Représentation publique d'un utilisateur DANS une autre ressource : ni email, ni
    password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str
    expires_in: int  # durée de validité, en secondes
