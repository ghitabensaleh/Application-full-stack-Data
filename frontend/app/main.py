from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.routers import items, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare — frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(items.router)
app.include_router(reservations.router)

MESSAGES_ERREUR = {
    403: "Vous n'avez pas le droit de faire cette action.",
    404: "Cette page n'existe pas ou plus.",
    503: "Le service est momentanément indisponible. Réessayez dans un instant.",
}


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> HTMLResponse:
    # Toute erreur du backend non traitée par une route arrive ici : jamais de stack trace
    # ni de JSON brut affiché. Une erreur 5xx du backend est présentée comme une indisponibilité.
    status_code = exc.status_code if exc.status_code < 500 else 503
    message = MESSAGES_ERREUR.get(status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=status_code
    )


@app.get("/", include_in_schema=False)
def accueil() -> RedirectResponse:
    return RedirectResponse("/items")
