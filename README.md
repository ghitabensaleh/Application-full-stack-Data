# GearShare API

API de **GearShare**, une plateforme de prêt de matériel entre étudiants, réalisée dans le cadre
du cours *Fullstack data application* (ESIEE, 2026).

À ce stade (TP2), l'API gère deux ressources stockées **en mémoire** (les données sont perdues
au redémarrage) : le matériel (`items`) et les réservations (`reservations`).

## Démarrer

Prérequis : Docker Desktop lancé.

```bash
docker compose up --build
```

- API : <http://localhost:8000> (`GET /health` renvoie `{"status": "ok"}`)
- Documentation interactive : <http://localhost:8000/docs>

En développement, le dossier `app/` est monté dans le conteneur et uvicorn tourne avec
`--reload` : chaque sauvegarde est prise en compte sans reconstruire l'image.

## Tests

```bash
docker compose run --rm api pytest --cov=app --cov-report=term-missing
```

Cas couverts, couverture et tests de mutation : [`TESTS.md`](TESTS.md).

## Routes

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
| `POST` | `/reservations/{reservation_id}/annuler` | 200 | 404, 409 (déjà annulée), 422 |

## Organisation

```text
app/
├── main.py               # application et inclusion des routers
├── routers/              # items.py, reservations.py
└── schemas/              # contrats Pydantic (entrées validées, sorties filtrées)
tests/                    # suite pytest (TestClient, fixtures dans conftest.py)
SPEC-reservations.md      # spécification donnée à l'agent pour générer reservations
REVIEW.md                 # review du code généré et corrections apportées
TESTS.md                  # stratégie de test, couverture, tests de mutation
tp-db/                    # TP3 : PostgreSQL seul (schéma, requêtes, index), voir tp-db/README.md
```
