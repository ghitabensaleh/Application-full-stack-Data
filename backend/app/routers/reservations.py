import logging

from fastapi import APIRouter, HTTPException, Path, Query

from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate

router = APIRouter(prefix="/reservations", tags=["reservations"])
logger = logging.getLogger(__name__)

# Codes d'erreur de la spec, déclarés pour qu'ils apparaissent dans /docs (sinon seuls 200 et
# 422 y figurent).
RESPONSE_404 = {404: {"description": "Réservation introuvable"}}
RESPONSE_409 = {409: {"description": "Réservation déjà annulée"}}

# Stockage propre à cette ressource : on ne touche pas au FAKE_DB de items.
FAKE_DB: dict[int, dict] = {}


def envoyer_notification_annulation(reservation_id: int) -> None:
    """Effet de bord de l'annulation. Un vrai envoi (e-mail…) remplacera ce log plus tard."""
    logger.info("Notification : réservation %s annulée", reservation_id)


def _next_id() -> int:
    return max(FAKE_DB, default=0) + 1


def _get_or_404(reservation_id: int) -> dict:
    reservation = FAKE_DB.get(reservation_id)
    if reservation is None:
        raise HTTPException(
            status_code=404, detail=f"Réservation {reservation_id} introuvable"
        )
    return reservation


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(payload: ReservationCreate):
    reservation_id = _next_id()
    reservation = {"id": reservation_id, **payload.model_dump(), "statut": "active"}
    FAKE_DB[reservation_id] = reservation
    return reservation


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    item_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
):
    reservations = list(FAKE_DB.values())
    if item_id is not None:
        reservations = [r for r in reservations if r["item_id"] == item_id]
    return reservations[:limit]


@router.get("/{reservation_id}", response_model=ReservationRead, responses=RESPONSE_404)
def get_reservation(reservation_id: int = Path(ge=1)):
    return _get_or_404(reservation_id)


def _annuler(reservation_id: int) -> dict:
    reservation = _get_or_404(reservation_id)
    if reservation["statut"] == "annulee":
        raise HTTPException(
            status_code=409, detail=f"Réservation {reservation_id} déjà annulée"
        )
    reservation["statut"] = "annulee"
    # Décision : l'annulation est acquise même si la notification échoue.
    try:
        envoyer_notification_annulation(reservation_id=reservation_id)
    except Exception:
        logger.exception("Échec de la notification d'annulation %s", reservation_id)
    return reservation


# Contrat utilisé par le frontend (séance 4) : un formulaire HTML envoie un POST au frontend,
# qui appelle ce PATCH avec {"statut": "annulee"}.
@router.patch(
    "/{reservation_id}",
    response_model=ReservationRead,
    responses={**RESPONSE_404, **RESPONSE_409},
)
def update_reservation(payload: ReservationUpdate, reservation_id: int = Path(ge=1)):
    return _annuler(reservation_id)


@router.post(
    "/{reservation_id}/annuler",
    response_model=ReservationRead,
    responses={**RESPONSE_404, **RESPONSE_409},
)
def cancel_reservation(reservation_id: int = Path(ge=1)):
    return _annuler(reservation_id)
