from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.avis import AvisService
from app.services.item import ItemService
from app.services.reservation import ReservationService


def get_db() -> Generator[Session, None, None]:
    """Une session par requête HTTP, qui est aussi la frontière transactionnelle : tout ce que
    la requête a écrit est validé à la fin, ou annulé si quoi que ce soit a levé."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]

# tokenUrl : ce qui fait fonctionner le bouton « Authorize » de Swagger.
# auto_error=False : sans jeton, FastAPI répondrait « Not authenticated » ; on veut le même 401
# (et le même message) que pour un jeton invalide.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(token: Annotated[str | None, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Même 401 quelle que soit la cause : jeton absent, malformé, mal signé, expiré, ou
    utilisateur disparu depuis son émission."""
    if token is None:
        raise CREDENTIALS_EXCEPTION
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise CREDENTIALS_EXCEPTION
    # On relit l'utilisateur en base : un compte supprimé ne doit plus rien pouvoir faire.
    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(UserRepository(db))


def get_item_service(db: DbSession) -> ItemService:
    return ItemService(ItemRepository(db), AvisRepository(db))


def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(ReservationRepository(db), ItemRepository(db))


def get_avis_service(db: DbSession) -> AvisService:
    return AvisService(AvisRepository(db), ReservationRepository(db))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]
AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]
