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


# Message affiché sur la fiche selon l'action demandée et la réponse du backend.
# annulee = annuler la réservation ; terminee = clôturer le prêt (propriétaire du matériel).
RETOURS_STATUT = {
    ("annulee", "ok"): "annulation=ok",
    ("annulee", 409): "annulation=deja",
    ("terminee", "ok"): "cloture=ok",
    ("terminee", 409): "cloture=pas_active",
}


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
        if exc.status_code == 403:
            return RedirectResponse(f"/items/{item_id}?refus=droit", status_code=303)
        retour = RETOURS_STATUT.get((statut, exc.status_code))
        if retour is None:
            raise  # 401, 404, 422, 503… : le gestionnaire global s'en charge
        return RedirectResponse(f"/items/{item_id}?{retour}", status_code=303)
    retour = RETOURS_STATUT.get((statut, "ok"), "")
    return RedirectResponse(f"/items/{item_id}?{retour}", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def laisser_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[str, Form()],
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    try:
        api_client.create_avis(token, reservation_id, note, commentaire or None)
    except ApiError as exc:
        # 403 (pas l'emprunteur), 409 (prêt pas terminé, avis déjà laissé), 422 (note) :
        # message sur la fiche. Les autres erreurs vont au gestionnaire global.
        if exc.status_code not in {403, 409, 422}:
            raise
        return render_item_detail(
            request,
            item_id,
            token,
            status_code=exc.status_code,
            erreurs_avis=exc.messages(),
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
