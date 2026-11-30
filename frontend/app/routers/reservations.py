from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.items import render_item_detail

router = APIRouter()

# Erreurs affichées sur le formulaire de réservation ; les autres vont à la page d'erreur.
ERREURS_FORMULAIRE = {409, 422}


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in ERREURS_FORMULAIRE:
            raise  # 404, 503… : le gestionnaire global s'en charge
        return render_item_detail(
            request,
            item_id,
            token,
            status_code=exc.status_code,
            erreurs=exc.messages(),
            saisie={"date_debut": date_debut, "date_fin": date_fin},
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


@router.post("/reservations/{reservation_id}")
def changer_statut(
    reservation_id: int,
    token: Token,
    statut: Annotated[str, Form()],
    item_id: Annotated[int, Form()],
) -> Response:
    # Un formulaire HTML ne sait envoyer que GET ou POST : le frontend reçoit un POST et
    # appelle PATCH sur l'API.
    try:
        api_client.update_reservation_statut(token, reservation_id, statut)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return RedirectResponse(f"/items/{item_id}?annulation=deja", status_code=303)
    return RedirectResponse(f"/items/{item_id}?annulation=ok", status_code=303)
