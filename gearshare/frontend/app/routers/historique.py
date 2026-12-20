from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def render_historique(
    request: Request,
    token: str | None,
    *,
    status_code: int = 200,
    erreurs_note: list[str] | None = None,
) -> HTMLResponse:
    # Sans jeton (ou jeton expiré), le backend répond 401 : le gestionnaire global renvoie vers
    # la connexion, avec suivant=/historique. Le frontend ne décide rien lui-même.
    emprunts = api_client.historique_emprunts(token)
    prets = api_client.historique_prets(token)
    return templates.TemplateResponse(
        request,
        "historique.html",
        {"emprunts": emprunts, "prets": prets, "erreurs_note": erreurs_note or []},
        status_code=status_code,
    )


@router.get("/historique", response_class=HTMLResponse)
def historique_page(request: Request, token: Token) -> HTMLResponse:
    return render_historique(request, token)


@router.post("/reservations/{reservation_id}/note-emprunteur")
def noter_emprunteur(
    request: Request,
    reservation_id: int,
    token: Token,
    note: Annotated[str, Form()],
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    try:
        api_client.noter_emprunteur(token, reservation_id, note, commentaire or None)
    except ApiError as exc:
        # 403 (pas le propriétaire), 409 (prêt pas terminé, déjà noté), 422 (note) : message
        # sur l'historique. Les autres erreurs vont au gestionnaire global.
        if exc.status_code not in {403, 409, 422}:
            raise
        return render_historique(
            request, token, status_code=exc.status_code, erreurs_note=exc.messages()
        )
    return RedirectResponse("/historique?note=ok", status_code=303)
