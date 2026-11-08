# GearShare

Plateforme de prêt de matériel entre étudiants, réalisée dans le cadre du cours *Fullstack data
application* (ESIEE, 2026).

À ce stade (TP4.1), le dépôt contient deux applications lancées par un seul `docker compose up` :

- **`backend/`** : l'API REST FastAPI, avec ses ressources `items` et `reservations` stockées
  **en mémoire** (les données sont perdues au redémarrage du backend) ;
- **`frontend/`** : une seconde application FastAPI qui sert des pages HTML (Jinja2) et ne
  communique avec le backend **que par son API REST**.

```text
navigateur ──HTML──► frontend :8080 ──HTTP/JSON──► backend :8000
```

## Démarrer

Prérequis : Docker Desktop lancé.

```bash
docker compose up --build
```

- Site : <http://localhost:8080>
- API : <http://localhost:8000> (`GET /health` renvoie `{"status": "ok"}`), documentation sur
  <http://localhost:8000/docs>

Les dossiers `app/` des deux services sont montés dans les conteneurs, et uvicorn tourne avec
`--reload` : chaque sauvegarde est prise en compte sans reconstruire l'image.

## Tests

```bash
docker compose exec backend pytest --cov=app --cov-report=term-missing
```

Cas couverts, couverture et tests de mutation : [`TESTS.md`](TESTS.md).

## Routes du backend

| Méthode | Route | Succès | Erreurs |
|---|---|---|---|
| `GET` | `/items` (`skip`, `limit`, `q`, `disponible`) | 200 | 422 |
| `POST` | `/items` | 201 | 422 |
| `GET` | `/items/{item_id}` | 200 | 404, 422 |
| `PUT` | `/items/{item_id}` | 200 | 404, 422 |
| `PATCH` | `/items/{item_id}` | 200 | 404, 422 |
| `DELETE` | `/items/{item_id}` | 204 | 404, 422 |
| `POST` | `/reservations` | 201 | 422 (dont `date_fin <= date_debut`) |
| `GET` | `/reservations` (`item_id`, `limit`) | 200 | 422 |
| `GET` | `/reservations/{reservation_id}` | 200 | 404, 422 |
| `PATCH` | `/reservations/{reservation_id}` avec `{"statut": "annulee"}` | 200 | 404, 409 (déjà annulée), 422 |
| `POST` | `/reservations/{reservation_id}/annuler` (route du TP1) | 200 | 404, 409, 422 |

## Pages du frontend

| Page | Rôle |
|---|---|
| `GET /` | Redirige vers `/items` |
| `GET /items` | Liste du matériel |
| `GET /items/new` | Formulaire de création (déclaré avant `/items/{item_id}`) |
| `POST /items` | Création, puis redirection `303` vers le détail (Post/Redirect/Get) ; erreur `422` du backend → formulaire réaffiché avec les messages et la saisie |
| `GET /items/{item_id}` | Détail, réservations de l'item, formulaire de réservation |
| `POST /items/{item_id}/reservations` | Réservation, puis `303` ; erreur `422` → page réaffichée avec les messages |
| `POST /reservations/{reservation_id}` | Annulation : le frontend reçoit un `POST` (formulaire HTML) et appelle `PATCH` sur l'API ; `409` → « Cette réservation est déjà annulée. » |

Règles respectées dans le frontend :

- tous les appels au backend passent par `frontend/app/api_client.py` (classe `ApiClient`, une
  seule instance, timeout de 10 s) ;
- l'adresse du backend vient de la variable `API_BASE_URL` (`http://backend:8000` dans Compose :
  dans le conteneur du frontend, `localhost` serait le frontend lui-même) ;
- aucune règle métier, aucune vérification de dates : c'est le backend qui valide ;
- pas de JavaScript, pas de `|safe` : un titre `<b>Test XSS</b>` s'affiche en texte ;
- une erreur non traitée par une route (backend arrêté, `404`…) donne une page d'erreur propre,
  jamais une stack trace.

## Organisation

```text
backend/
├── app/                  # API : main.py, routers/, schemas/
├── tests/                # suite pytest (TestClient, fixtures dans conftest.py)
├── Dockerfile
├── pytest.ini
└── requirements.txt
frontend/
├── app/
│   ├── main.py           # application, fichiers statiques, page d'erreur globale
│   ├── api_client.py     # le SEUL module qui appelle le backend
│   ├── templating.py     # configuration Jinja2
│   ├── routers/          # items.py, reservations.py : routes de pages
│   ├── templates/        # base.html, erreur.html, items/
│   └── static/style.css
├── Dockerfile
└── requirements.txt
docker-compose.yml        # services backend et frontend
SPEC-reservations.md      # spécification donnée à l'agent pour générer reservations (TP1)
REVIEW.md                 # review du code généré et corrections apportées (TP1)
TESTS.md                  # stratégie de test du backend (TP2)
tp-db/                    # TP3 : PostgreSQL seul (schéma, requêtes, index), voir tp-db/README.md
```
