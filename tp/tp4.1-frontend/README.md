# tp4.1-frontend — Un frontend séparé, branché sur l'API (TP4.1)

Le TP4.1 sépare le projet en deux applications : l'API part dans `backend/`, et un frontend
FastAPI + Jinja2 affiche des pages HTML en ne parlant au backend **que par son API REST**.

Le code fait partie du projet : il est dans `gearshare/`. Ce dossier en donne le plan. Pour voir
le dépôt exactement à la fin de la séance : `git checkout TP4.1`.

## Ce qui a été fait

| Étape | Résultat | Où |
|---|---|---|
| 0 | API déplacée dans `backend/` ; annulation par `PATCH /reservations/{id}` | [`gearshare/backend/`](../../gearshare/backend) |
| 1 à 5 | Frontend : liste, détail, création d'un objet, réservation, annulation | [`gearshare/frontend/app/`](../../gearshare/frontend/app) |
| 1 | Un seul module appelle le backend, avec un timeout | [`api_client.py`](../../gearshare/frontend/app/api_client.py) |
| 2 à 5 | Routes de pages et gabarits | [`routers/`](../../gearshare/frontend/app/routers), [`templates/`](../../gearshare/frontend/app/templates) |
| 6 | README à deux services, `docker compose up` lance les deux | [`docker-compose.yml`](../../gearshare/docker-compose.yml) |

Règles respectées : aucune règle métier dans le frontend, adresse du backend lue dans
`API_BASE_URL`, formulaires en `POST` puis redirection `303` (Post/Redirect/Get), erreurs `409`
et `422` du backend réaffichées dans la page, pas de JavaScript ni de `|safe`.

## Vérifier

```bash
git checkout TP4.1          # état de fin de séance (API encore en mémoire)
docker compose up --build
docker compose exec backend pytest
```

Puis <http://localhost:8080> : liste, création d'un objet, réservation, annulation. Revenir
ensuite au projet final avec `git checkout main`.
