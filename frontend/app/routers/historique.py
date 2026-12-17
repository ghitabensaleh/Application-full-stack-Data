from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.api_client import api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/historique", response_class=HTMLResponse)
def historique_page(request: Request, token: Token) -> HTMLResponse:
    # Sans jeton (ou jeton expiré), le backend répond 401 : le gestionnaire global renvoie vers
    # la connexion, avec suivant=/historique. Le frontend ne décide rien lui-même.
    emprunts = api_client.historique_emprunts(token)
    prets = api_client.historique_prets(token)
    return templates.TemplateResponse(
        request, "historique.html", {"emprunts": emprunts, "prets": prets}
    )
