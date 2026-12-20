from datetime import date
from pathlib import Path

from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).parent

# Jinja2Templates active l'échappement automatique sur les .html : une donnée utilisateur
# contenant du HTML est affichée en texte, jamais interprétée.
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# Affichage seulement : l'API garde les valeurs techniques (« terminee », « 2027-01-05 »), le site
# les montre en français, de la même façon sur toutes les pages.
LIBELLES_STATUT = {"active": "En cours", "annulee": "Annulée", "terminee": "Terminée"}


def date_fr(valeur: str | None) -> str:
    """« 2027-01-05 » → « 05/01/2027 ». Une valeur inattendue est affichée telle quelle."""
    if not valeur:
        return ""
    try:
        return date.fromisoformat(str(valeur)).strftime("%d/%m/%Y")
    except ValueError:
        return str(valeur)


def statut(valeur: str) -> str:
    return LIBELLES_STATUT.get(valeur, valeur)


templates.env.filters["date_fr"] = date_fr
templates.env.filters["statut"] = statut
