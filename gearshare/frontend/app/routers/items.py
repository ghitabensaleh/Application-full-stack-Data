from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def render_item_detail(
    request: Request, item_id: int, token: str | None, status_code: int = 200, **contexte: Any
) -> HTMLResponse:
    """Page de détail d'un item avec ses réservations. Réutilisée pour réafficher le formulaire
    de réservation en erreur (routers/reservations.py)."""
    item = api_client.get_item(item_id)  # public
    # Les réservations exigent un jeton côté backend. Sans cookie, on n'appelle pas : la fiche
    # reste consultable. Avec un cookie expiré, le backend répond 401 → page de connexion.
    reservations = api_client.list_reservations(token, item_id) if token else None
    # Qui est connecté, et sur quels emprunts il a déjà laissé un avis : la page n'affiche que
    # les actions qu'il a le droit de faire. Le backend reste seul juge (403/409).
    utilisateur_id = None
    avis_laisses: set[int] = set()
    emprunteurs: dict[int, str] = {}  # réservation → nom de l'emprunteur, pour le propriétaire
    if token:
        utilisateur_id = api_client.me(token)["id"]
        avis_laisses = {
            emprunt["id"]
            for emprunt in api_client.historique_emprunts(token)
            if emprunt["avis_laisse"]
        }
        if utilisateur_id == item["owner"]["id"]:
            emprunteurs = {
                pret["id"]: pret["emprunteur"]["display_name"]
                for pret in api_client.historique_prets(token)
            }
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "utilisateur_id": utilisateur_id,
            "est_proprietaire": utilisateur_id == item["owner"]["id"],
            "avis_laisses": avis_laisses,
            "emprunteurs": emprunteurs,
            **contexte,
        },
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
    token: Token,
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
    # Pas d'owner_id : le backend le déduit du jeton.
    data = {**saisie, "description": description or None}
    try:
        item = api_client.create_item(token, data)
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
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    return render_item_detail(request, item_id, token)
