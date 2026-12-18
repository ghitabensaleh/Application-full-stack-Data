from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import AvisServiceDep, CurrentUser, ReservationServiceDep, get_current_user
from app.models.avis import Avis
from app.models.reservation import Reservation
from app.schemas.avis import AvisCreate, AvisRead
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate

# Toutes les routes exigent un utilisateur connecté (401 sinon).
router = APIRouter(
    prefix="/reservations", tags=["reservations"], dependencies=[Depends(get_current_user)]
)

# Codes d'erreur du contrat, déclarés pour qu'ils apparaissent dans /docs.
RESPONSE_404 = {404: {"description": "Réservation introuvable"}}
RESPONSE_409 = {409: {"description": "Conflit : créneau pris, item indisponible, déjà annulée"}}


@router.post(
    "",
    response_model=ReservationRead,
    status_code=201,
    responses={404: {"description": "Item introuvable"}, **RESPONSE_409},
)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> Reservation:
    # L'emprunteur vient du jeton, jamais du corps.
    return service.creer(
        item_id=payload.item_id,
        borrower_id=current_user.id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[Reservation]:
    return service.lister(item_id=item_id, skip=skip, limit=limit)


@router.get("/{reservation_id}", response_model=ReservationRead, responses=RESPONSE_404)
def get_reservation(
    service: ReservationServiceDep, reservation_id: int = Path(ge=1)
) -> Reservation:
    return service.get(reservation_id)


@router.patch(
    "/{reservation_id}",
    response_model=ReservationRead,
    responses={
        403: {"description": "Pas le droit de faire cette transition"},
        **RESPONSE_404,
        **RESPONSE_409,
    },
)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    """`annulee` : emprunteur ou propriétaire du matériel. `terminee` (clôture du prêt) :
    propriétaire du matériel seulement. Dans les deux cas, la réservation doit être active."""
    return service.changer_statut(reservation_id, payload.statut, current_user_id=current_user.id)


@router.post(
    "/{reservation_id}/avis",
    response_model=AvisRead,
    status_code=201,
    responses={
        403: {"description": "Seul l'emprunteur peut laisser un avis"},
        **RESPONSE_404,
        409: {"description": "Prêt pas terminé, ou avis déjà laissé"},
    },
)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: int = Path(ge=1),
) -> Avis:
    # L'auteur vient du jeton, jamais du corps.
    return service.creer(
        reservation_id=reservation_id,
        auteur_id=current_user.id,
        note=payload.note,
        commentaire=payload.commentaire,
    )


@router.post(
    "/{reservation_id}/note-emprunteur",
    response_model=AvisRead,
    status_code=201,
    responses={
        403: {"description": "Seul le propriétaire du matériel peut noter l'emprunteur"},
        **RESPONSE_404,
        409: {"description": "Prêt pas terminé, ou emprunteur déjà noté"},
    },
)
def noter_emprunteur(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: int = Path(ge=1),
) -> Avis:
    # L'auteur vient du jeton, jamais du corps.
    return service.noter_emprunteur(
        reservation_id=reservation_id,
        auteur_id=current_user.id,
        note=payload.note,
        commentaire=payload.commentaire,
    )
