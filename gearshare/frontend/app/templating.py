from pathlib import Path

from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).parent

# Jinja2Templates active l'échappement automatique sur les .html : une donnée utilisateur
# contenant du HTML est affichée en texte, jamais interprétée.
templates = Jinja2Templates(directory=BASE_DIR / "templates")
