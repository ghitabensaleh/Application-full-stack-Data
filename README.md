# GearShare

Plateforme de prêt de matériel entre étudiants, réalisée dans le cadre du cours *Fullstack data
application* (ESIEE, 2026).

Le socle a été construit TP après TP (TP1 à TP5, chacun marqué par un tag Git). Trois features
s'y ajoutent, chacune avec sa fiche, son plan, sa revue et ses traces (voir [Features](#features)) :

- **avis sur les prêts terminés** : le prêteur clôture le prêt, l'emprunteur note le matériel ;
- **historique de mes prêts** : mes emprunts et les prêts de mon matériel ;
- **le prêteur note l'emprunteur** : sa réputation est visible par les prêteurs concernés.

Trois services sont lancés par un seul `docker compose up` :

- **`db`** : PostgreSQL 17, données dans un volume nommé ;
- **`backend/`** : l'API REST FastAPI, organisée en couches (routers / services / repositories /
  models / schemas) avec SQLAlchemy 2.0 et des migrations Alembic ;
- **`frontend/`** : une seconde application FastAPI qui sert des pages HTML (Jinja2) et ne
  communique avec le backend **que par son API REST**.

Un service `migrate` applique les migrations avant que le backend ne démarre.

```text
navigateur ──HTML──► frontend :8080 ──HTTP/JSON──► backend :8000 ──SQL──► db (PostgreSQL)
```

## Guide de lecture

### Le projet, bloc par bloc de la grille

| Ce que vous cherchez | Où le trouver |
|---|---|
| Démarrer le projet | [Démarrer](#démarrer) : `cp .env.example .env`, puis `docker compose up --build` |
| Specs des features | `docs/features/<feature>/fiche.md` (tableau [Features](#features)) |
| Instructions projet données à l'agent | [`AGENTS.md`](AGENTS.md), skill et agents dans [`.github/`](.github) |
| Plans validés | `docs/features/<feature>/plan.md` |
| Documents de review | `docs/features/<feature>/revue.md` (checklist, défauts, décisions, mutations) |
| Traces de prompts et itérations | `docs/features/<feature>/prompts.md` |
| API, schéma, migrations, auth, erreurs | [Routes du backend](#routes-du-backend), `backend/app/`, `backend/alembic/versions/` |
| Tests | [Tests](#tests) : `docker compose exec backend pytest` (210 tests) |
| Pull requests et reviews | Onglet *Pull requests* du dépôt : une PR par feature, chacune avec sa revue |
| Retour d'expérience | [`docs/retour-experience.md`](docs/retour-experience.md) |

### Les livrables des TP

Les fichiers des TP sont restés aux emplacements imposés par les sujets. Chaque TP est aussi
marqué par un tag Git (`git checkout TP3`, par exemple) qui montre le dépôt à la fin de la séance.

| TP | Livrables | Tag |
|---|---|---|
| TP1 : API | [`SPEC-reservations.md`](SPEC-reservations.md), [`REVIEW.md`](REVIEW.md) | `TP1` |
| TP2 : tests | [`TESTS.md`](TESTS.md), `backend/tests/` | `TP2` |
| TP3 : PostgreSQL | [`tp-db/`](tp-db) (schéma, requêtes, mesures, review du schéma) | `TP3` |
| TP4.1 : frontend | `frontend/` | `TP4.1` |
| TP4.2 : backend en couches | [`docs/choix-migrations.md`](docs/choix-migrations.md), [`docs/review-migrations.md`](docs/review-migrations.md), [`docs/review-couches.md`](docs/review-couches.md), [`docs/cas-tests-chevauchement.md`](docs/cas-tests-chevauchement.md) | `TP4.2` |
| TP5 : authentification | `backend/app/core/security.py`, `backend/tests/test_auth.py`, `test_autorisations.py` | `TP5` |
| TP6 : développement agentique | `AGENTS.md`, `.github/`, `docs/templates/`, puis les trois features | — |

## Démarrer

Prérequis : Docker Desktop lancé.

```bash
cp .env.example .env
docker compose up --build
```

`.env` contient la configuration (identifiants de la base, URL de connexion, secret JWT). Il
n'est jamais commité : seul `.env.example`, qui documente les variables attendues, l'est.
Remplacez la valeur factice de `JWT_SECRET` par un vrai secret : `openssl rand -hex 32`.

Créez ensuite un compte depuis le site (« Créer un compte ») ou par l'API
(`POST /auth/register`).

- Site : <http://localhost:8080>
- API : <http://localhost:8000> (`GET /health` renvoie `{"status": "ok"}`), documentation sur
  <http://localhost:8000/docs>

Les dossiers `app/` des deux services sont montés dans les conteneurs, et uvicorn tourne avec
`--reload` : chaque sauvegarde est prise en compte sans reconstruire l'image.

Pour repartir d'une base vide : `docker compose down -v && docker compose up --build`.
C'est aussi obligatoire une fois après le passage de PostgreSQL 16 à 17 : un volume créé par une
version majeure n'est pas lisible par la suivante.

## Tests

```bash
docker compose exec backend pytest --cov=app --cov-report=term-missing
```

Les tests tournent sur une base PostgreSQL dédiée, `gearshare_test` (créée au premier démarrage
par `db/init/01-base-de-test.sql`), reconstruite par les migrations à chaque lancement, avec une
transaction annulée après chaque test. Détails : [`TESTS.md`](TESTS.md).

## Routes du backend

| Méthode | Route | Succès | Erreurs |
|---|---|---|---|
| `POST` | `/auth/register` | 201 | 409 (email pris), 422 |
| `POST` | `/auth/login` (formulaire OAuth2 : `username` = email) | 200 | 401 |
| `GET` | `/auth/me` 🔒 | 200 | 401 |
| `GET` | `/auth/me/emprunts` 🔒 (mes réservations, 50 plus récentes) | 200 | 401 |
| `GET` | `/auth/me/prets` 🔒 (réservations de mon matériel, 50 plus récentes, avec la réputation de chaque emprunteur) | 200 | 401 |
| `GET` | `/items` (`skip`, `limit`, `q`, `disponible`) | 200 | 422 |
| `POST` | `/items` 🔒 (propriétaire = utilisateur connecté) | 201 | 401, 422 |
| `GET` | `/items/{item_id}` (avec `note_moyenne` et `nb_avis`) | 200 | 404, 422 |
| `PUT` | `/items/{item_id}` 🔒 propriétaire | 200 | 401, 403, 404, 422 |
| `PATCH` | `/items/{item_id}` 🔒 propriétaire | 200 | 401, 403, 404, 422 |
| `DELETE` | `/items/{item_id}` 🔒 propriétaire | 204 | 401, 403, 404, 422 |
| `POST` | `/reservations` 🔒 (emprunteur = utilisateur connecté) | 201 | 401, 404 (item), 409 (créneau pris, item indisponible), 422 |
| `GET` | `/reservations` 🔒 (`item_id`, `skip`, `limit`) | 200 | 401, 422 |
| `GET` | `/reservations/{reservation_id}` 🔒 | 200 | 401, 404, 422 |
| `PATCH` | `/reservations/{reservation_id}` 🔒 avec `{"statut": "annulee"}` (emprunteur ou propriétaire) ou `{"statut": "terminee"}` (clôture du prêt, propriétaire du matériel) | 200 | 401, 403, 404, 409 (pas active), 422 |
| `POST` | `/reservations/{reservation_id}/avis` 🔒 emprunteur d'un prêt terminé, note 1 à 5 | 201 | 401, 403, 404, 409 (pas terminé, avis déjà laissé), 422 |
| `POST` | `/reservations/{reservation_id}/note-emprunteur` 🔒 propriétaire de l'objet, prêt terminé, note 1 à 5 | 201 | 401, 403, 404, 409 (pas terminé, déjà noté, se noter soi-même), 422 |

🔒 : jeton `Authorization: Bearer <jwt>` obligatoire ; sans jeton valide, `401` avec
`WWW-Authenticate: Bearer`, quelle que soit la cause. La propriété est vérifiée dans les services
(`403`). Le jeton (HS256) contient seulement `sub`, `iat` et `exp`, et dure 60 minutes : un jeton
ne se révoque pas, d'où cette durée courte.

Un item expose son propriétaire (`owner` : `id` et `display_name`, jamais l'email ni le hash).
`tarif_jour` est un décimal exact, sérialisé en chaîne (`"8.50"`).

## Pages du frontend

| Page | Rôle |
|---|---|
| `GET /` | Redirige vers `/items` |
| `GET /items` | Liste du matériel |
| `GET /items/new` | Formulaire de création (déclaré avant `/items/{item_id}`) |
| `POST /items` | Création, puis redirection `303` vers le détail (Post/Redirect/Get) ; erreur `422` du backend → formulaire réaffiché avec les messages et la saisie |
| `GET /connexion`, `POST /connexion` | Connexion : pose le cookie `access_token` (`HttpOnly`, `SameSite=Lax`, `Secure` selon `COOKIE_SECURE`), puis retour à `suivant` (chemin local uniquement) |
| `GET /inscription`, `POST /inscription` | Création de compte, puis redirection vers la connexion |
| `POST /deconnexion` | Supprime le cookie (bouton de formulaire, jamais un lien) |
| `GET /items/{item_id}` | Détail ; réservations et formulaire de réservation si connecté |
| `POST /items/{item_id}/reservations` | Réservation, puis `303` ; erreur `409`/`422` → page réaffichée avec les messages |
| `POST /reservations/{reservation_id}` | Annulation (emprunteur) ou clôture (propriétaire) : le frontend reçoit un `POST` (formulaire HTML) et appelle `PATCH` sur l'API ; `403` et `409` → message sur la fiche |
| `POST /reservations/{reservation_id}/avis` | Avis de l'emprunteur sur un prêt terminé, puis `303` ; `403`/`409`/`422` → fiche réaffichée avec les messages |
| `GET /historique` | Mon historique : mes emprunts et les prêts de mon matériel, avec la réputation de chaque emprunteur (connexion obligatoire) |
| `POST /reservations/{reservation_id}/note-emprunteur` | Note du prêteur sur l'emprunteur d'un prêt terminé, puis `303` vers l'historique ; `403`/`409`/`422` → historique réaffiché avec les messages |

Règles respectées dans le frontend :

- tous les appels au backend passent par `frontend/app/api_client.py` (classe `ApiClient`, une
  seule instance, timeout de 10 s) ;
- l'adresse du backend vient de la variable `API_BASE_URL` (`http://backend:8000` dans Compose :
  dans le conteneur du frontend, `localhost` serait le frontend lui-même) ;
- aucune règle métier, aucune vérification de dates : c'est le backend qui valide ;
- le jeton est lu dans le cookie et passé en paramètre à chaque appel du client d'API, jamais
  rangé dans l'instance partagée ; le frontend ne connaît pas `JWT_SECRET` et ne vérifie jamais
  le jeton ;
- un `401` du backend (pas connecté, jeton expiré, compte supprimé) renvoie à la page de
  connexion et efface le cookie ;
- pas de JavaScript, pas de `|safe` : un titre `<b>Test XSS</b>` s'affiche en texte ;
- une erreur non traitée par une route (backend arrêté, `404`…) donne une page d'erreur propre,
  jamais une stack trace.

## Organisation

```text
backend/
├── alembic/versions/     # migrations, relues et testées en aller-retour
├── alembic.ini           # sqlalchemy.url vide : l'URL vient de l'environnement
├── app/
│   ├── main.py           # application, traduction exceptions métier → codes HTTP
│   ├── core/             # config.py, exceptions.py, security.py (hachage, JWT)
│   ├── db/session.py     # engine et fabrique de sessions
│   ├── api/deps.py       # get_db, get_current_user, services injectés
│   ├── models/           # modèles SQLAlchemy (user, item, reservation, avis)
│   ├── schemas/          # contrats Pydantic de l'API
│   ├── repositories/     # requêtes, aucun commit()
│   ├── services/         # règles métier, aucune notion d'HTTP
│   └── routers/          # routes : traduction HTTP ↔ service
├── tests/                # suite pytest sur la base de test (un fichier par sujet)
├── Dockerfile
├── pytest.ini
└── requirements.txt
frontend/
├── app/
│   ├── main.py           # application, fichiers statiques, page d'erreur globale
│   ├── api_client.py     # le SEUL module qui appelle le backend
│   ├── auth.py           # lecture du cookie access_token, COOKIE_SECURE
│   ├── templating.py     # configuration Jinja2
│   ├── routers/          # auth, items, reservations, historique : routes de pages
│   ├── templates/        # base, erreur, auth/, items/, historique
│   └── static/style.css
├── Dockerfile
└── requirements.txt
db/init/                  # scripts joués au premier démarrage de PostgreSQL (base de test)
docs/
├── features/             # une feature = fiche.md, plan.md, revue.md, prompts.md
│   ├── avis/
│   ├── historique/
│   └── note-emprunteur/
├── templates/            # modèles de fiche et de plan (TP6)
├── retour-experience.md  # où l'agent s'est trompé, comment je l'ai vu, ce que j'ai corrigé
└── *.md                  # livrables du TP4.2 (migrations, couches, chevauchement)
.github/                  # skill fiche-feature, agents planificateur et relecteur (TP6)
AGENTS.md                 # instructions communes à tout agent de code (TP6)
docker-compose.yml        # services db, migrate, backend, frontend
.env.example              # variables attendues (copier en .env)
SPEC-reservations.md      # spécification donnée à l'agent pour générer reservations (TP1)
REVIEW.md                 # review du code généré et corrections apportées (TP1)
TESTS.md                  # stratégie de test du backend (TP2)
tp-db/                    # TP3 : PostgreSQL seul (schéma, requêtes, index), voir tp-db/README.md
```

## Features

Chaque feature suit le même parcours : fiche, plan validé, implémentation étape par étape, revue,
pull request. Les instructions communes aux agents de code sont dans [`AGENTS.md`](AGENTS.md).

| Feature | Fiche | Plan | Revue | Prompts |
|---|---|---|---|---|
| Avis sur les prêts terminés | [fiche](docs/features/avis/fiche.md) | [plan](docs/features/avis/plan.md) | [revue](docs/features/avis/revue.md) | [prompts](docs/features/avis/prompts.md) |
| Historique de mes prêts | [fiche](docs/features/historique/fiche.md) | [plan](docs/features/historique/plan.md) | [revue](docs/features/historique/revue.md) | [prompts](docs/features/historique/prompts.md) |
| Le prêteur note l'emprunteur | [fiche](docs/features/note-emprunteur/fiche.md) | [plan](docs/features/note-emprunteur/plan.md) | [revue](docs/features/note-emprunteur/revue.md) | [prompts](docs/features/note-emprunteur/prompts.md) |

Ce que l'agent a bien ou mal fait, et comment je m'en suis aperçue :
[`docs/retour-experience.md`](docs/retour-experience.md).
