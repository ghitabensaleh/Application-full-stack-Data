# AGENTS.md — GearShare

Plateforme de prêt de matériel entre étudiants. Ce fichier est la source de vérité pour tout
agent de code qui travaille sur ce dépôt.

## Stack

Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 17, pytest, Docker Compose. Frontend :
FastAPI + Jinja2, sans JavaScript.

## Arborescence

Le projet est dans le dossier `gearshare/` du dépôt : les chemins ci-dessous lui sont relatifs,
et les commandes se lancent depuis ce dossier. Les livrables des TP sont dans `tp/`, un dossier par TP.

- `backend/app/` : `routers/` (HTTP seulement) → `services/` (règles métier) →
  `repositories/` (requêtes, aucun `commit()`) → `models/` (SQLAlchemy) ; `schemas/` (Pydantic),
  `core/` (config, exceptions métier, sécurité), `api/deps.py` (session, `CurrentUser`).
- `backend/alembic/versions/` : migrations. `backend/tests/` : suite pytest.
- `frontend/app/` : `api_client.py` (seul module qui appelle le backend), `routers/`, `templates/`.
- `docs/features/<nom>/` : fiche et plan de chaque feature. `docs/templates/` : modèles.

## Commandes

```bash
cp .env.example .env                                   # puis un vrai JWT_SECRET
docker compose up -d --build                           # db, migrate, backend, frontend
docker compose exec backend pytest                     # tests (base gearshare_test)
docker compose run --rm backend alembic revision --autogenerate -m "<message>"
docker compose run --rm migrate                        # applique les migrations
```

## Conventions

- Validation des entrées dans les schémas Pydantic (`extra="forbid"`), jamais dans des `if` du
  router.
- Règles métier dans les services ; elles lèvent des exceptions de `core/exceptions.py`
  (`RessourceIntrouvable` → 404, `ConflitMetier` → 409, `AccesRefuse` → 403), traduites en un
  seul endroit (`main.py`). Pas de `HTTPException` dans un service.
- Une transaction par requête (`get_db`) : les repositories font `flush()`, jamais `commit()`.
- Contraintes de base nommées (`CHECK`, `UNIQUE`, clés étrangères indexées).
- Toute modification de modèle donne une migration relue, avec un `downgrade()` testé.
- Tests : `TestClient` sur la base de test, clients `client`, `client_alice`, `client_bob`,
  `client_chloe` ; un test par critère d'acceptation, nommé `test_ac_<story>_<critère>_<quoi>`.
- Frontend : erreurs de l'API traduites en messages, Post/Redirect/Get, jeton passé en paramètre
  à `ApiClient`.

## Interdits

- Aucun secret dans le code ni dans un fichier commité (`.env` est ignoré par Git).
- Ne jamais modifier une migration déjà appliquée : en ajouter une nouvelle.
- Ne jamais lire l'identité dans le corps d'une requête : elle vient du jeton (`CurrentUser`).
- Ne pas toucher à des fichiers hors du plan de la feature en cours sans le signaler.

## Définition de « terminé »

Tests au vert (`docker compose exec backend pytest`), migration réversible, critères
d'acceptation de la fiche couverts par des tests, recette manuelle du plan jouée.
