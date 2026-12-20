from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AuthServiceDep, AvisServiceDep, CurrentUser, ReservationServiceDep
from app.core.config import settings
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.reservation import EmpruntRead, PretRead
from app.schemas.user import TokenRead, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
def register(payload: UserCreate, service: AuthServiceDep) -> User:
    return service.register(
        email=payload.email, password=payload.password, display_name=payload.display_name
    )


@router.post("/login", response_model=TokenRead)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], service: AuthServiceDep
) -> TokenRead:
    # Formulaire OAuth2 : le champ username porte l'email.
    user = service.authenticate(email=form.username, password=form.password)
    if user is None:
        # Même message que l'email existe ou non : pas d'énumération des comptes.
        raise HTTPException(
            status_code=401,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenRead(
        access_token=create_access_token(user.id),
        token_type="bearer",
        expires_in=settings.jwt_expire_minutes * 60,
    )


@router.get("/me", response_model=UserRead)
def me(current_user: CurrentUser) -> User:
    return current_user


# Historique de l'utilisateur connecté : aucun paramètre ne désigne qui l'on regarde, l'identité
# vient du jeton. On ne peut donc pas lire l'historique d'un autre.
# Chaque emprunt indique si l'avis sur l'objet a déjà été laissé : le frontend n'affiche alors
# plus le formulaire.
@router.get("/me/emprunts", response_model=list[EmpruntRead])
def mes_emprunts(
    current_user: CurrentUser, service: ReservationServiceDep, avis: AvisServiceDep
) -> list[EmpruntRead]:
    emprunts = service.historique_emprunts(current_user.id)
    # Une requête pour toute la liste, quel que soit le nombre d'emprunts.
    deja_notes = avis.emprunts_deja_notes([emprunt.id for emprunt in emprunts])
    return [
        EmpruntRead.model_validate(emprunt).model_copy(
            update={"avis_laisse": emprunt.id in deja_notes}
        )
        for emprunt in emprunts
    ]


# Chaque prêt porte la réputation de son emprunteur : visible du seul prêteur, dans ses prêts.
@router.get("/me/prets", response_model=list[PretRead])
def mes_prets(
    current_user: CurrentUser, service: ReservationServiceDep, avis: AvisServiceDep
) -> list[PretRead]:
    prets = service.historique_prets(current_user.id)
    # Deux requêtes pour toute la liste, quel que soit le nombre de prêts.
    reputations = avis.reputations_emprunteurs({pret.borrower_id for pret in prets})
    deja_notes = avis.prets_deja_notes([pret.id for pret in prets])
    lignes = []
    for pret in prets:
        moyenne, nombre = reputations.get(pret.borrower_id, (None, 0))
        lignes.append(
            PretRead.model_validate(pret).model_copy(
                update={
                    "emprunteur_note_moyenne": moyenne,
                    "emprunteur_nb_notes": nombre,
                    "emprunteur_deja_note": pret.id in deja_notes,
                }
            )
        )
    return lignes
