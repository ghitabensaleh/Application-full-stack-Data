from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.templating import templates

router = APIRouter()

# TODO séance 5 : provisoire. Le propriétaire et l'emprunteur seront l'utilisateur connecté,
# déduit du jeton par le backend, et ce champ disparaîtra. 1 = l'utilisateur de démonstration
# inséré en base (voir README).
DEMO_USER_ID = 1


def render_item_detail(
    request: Request, item_id: int, status_code: int = 200, **contexte: Any
) -> HTMLResponse:
    """Page de détail d'un item avec ses réservations. Réutilisée pour réafficher le formulaire
    de réservation en erreur (routers/reservations.py)."""
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(item_id)
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {"item": item, "reservations": reservations, **contexte},
        status_code=status_code,
    )


@router.get("/items", response_class=HTMLResponse)
def list_items_page(request: Request) -> HTMLResponse:
    items = api_client.list_items()
    return templates.TemplateResponse(request, "items/list.html", {"items": items})


# Déclarée AVANT /items/{item_id} : sinon "new" serait lu comme un item_id et refusé en 422.
@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {"saisie": {}})


@router.post("/items")
def create_item(
    request: Request,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[str, Form()],
    description: Annotated[str, Form()] = "",
    # Une case non cochée n'envoie rien : sans défaut, la décocher provoquerait un 422.
    disponible: Annotated[bool, Form()] = False,
) -> Response:
    saisie = {
        "titre": titre,
        "description": description,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    # tarif_jour est transmis tel que saisi : c'est le backend qui valide, pas le frontend.
    data = {**saisie, "description": description or None, "owner_id": DEMO_USER_ID}
    try:
        item = api_client.create_item(data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "saisie": saisie},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}?creation=ok", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int) -> HTMLResponse:
    return render_item_detail(request, item_id)
