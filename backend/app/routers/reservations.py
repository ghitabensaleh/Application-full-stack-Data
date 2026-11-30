from fastapi import APIRouter, Path, Query

from app.api.deps import ReservationServiceDep
from app.models.reservation import Reservation
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate

router = APIRouter(prefix="/reservations", tags=["reservations"])

# Codes d'erreur du contrat, déclarés pour qu'ils apparaissent dans /docs.
RESPONSE_404 = {404: {"description": "Réservation introuvable"}}
RESPONSE_409 = {409: {"description": "Conflit : créneau pris, item indisponible, déjà annulée"}}


@router.post(
    "",
    response_model=ReservationRead,
    status_code=201,
    responses={404: {"description": "Item ou emprunteur introuvable"}, **RESPONSE_409},
)
def create_reservation(payload: ReservationCreate, service: ReservationServiceDep) -> Reservation:
    return service.creer(
        item_id=payload.item_id,
        borrower_id=payload.borrower_id,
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
    responses={**RESPONSE_404, **RESPONSE_409},
)
def update_reservation(
    payload: ReservationUpdate,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    """Seul `{"statut": "annulee"}` est accepté : on ne peut annuler qu'une réservation active."""
    return service.annuler(reservation_id)
