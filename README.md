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

## Essayer en 5 minutes

Prérequis : Docker Desktop lancé.

**1. Lancer le projet** (depuis la racine du dépôt) :

```bash
cd gearshare
cp .env.example .env
docker compose up --build
```

**2. Charger les données de démonstration**, dans un second terminal, une fois le site lancé :

```bash
cd gearshare
docker compose exec backend python -m app.demo
```

La commande crée trois comptes, cinq objets et des prêts à chaque étape : terminés et notés,
terminés en attente d'avis, à venir. Rien à créer à la main. La relancer ne crée rien en double.

**3. Ouvrir <http://localhost:8080>** et se connecter (« Se connecter ») avec l'un des comptes.
Le mot de passe est le même pour les trois : `gearshare-demo`.

| Compte | Email | Son rôle dans la démo |
|---|---|---|
| Alice | `alice@gearshare.fr` | Prête une perceuse, un vidéoprojecteur et une tente ; a aussi emprunté l'appareil photo de Bob |
| Bob | `bob@gearshare.fr` | Emprunte souvent ; prête un appareil photo |
| Chloé | `chloe@gearshare.fr` | A emprunté la perceuse ; sa calculatrice est retirée du prêt |

**4. Le parcours conseillé** : chaque étape montre une feature.

| Connecté en tant que | Aller sur | Ce qu'on voit, ce qu'on peut faire | Feature |
|---|---|---|---|
| *(personne)* | Objets → Perceuse sans fil | Note moyenne **4.5 / 5 (2 avis)**, visible sans être connecté | Avis |
| Alice | Mon historique | **Mes prêts** : chaque emprunteur avec sa réputation. Chloé n'est pas encore notée : la **noter** avec le formulaire de la ligne | Historique, note de l'emprunteur |
| Alice | Objets → Tente 2 places | La réservation de Bob, à venir : **Clôturer** le prêt (seul le propriétaire voit ce bouton) | Avis (clôture) |
| Bob | Objets → Vidéoprojecteur | Prêt terminé : **laisser un avis**. Le formulaire disparaît ensuite (« Avis laissé, merci. ») et la note de l'objet s'affiche | Avis |
| Bob | Objets → Tente 2 places | Si Alice a clôturé : laisser un avis ; sinon, **Annuler** sa réservation | Avis |
| Bob | Objets → Perceuse sans fil | **Réserver** des dates qui chevauchent une réservation : refus « Ce créneau est déjà réservé » | Socle (TP1) |
| Bob | Mon historique | **Mes emprunts** et **Mes prêts** (Alice lui a emprunté son appareil photo) | Historique |

Pour l'API seule : <http://localhost:8000/docs>, bouton « Authorize » avec l'un des comptes
ci-dessus (champ `username` = l'email).

Pour tout remettre à zéro : `docker compose down -v`, puis les étapes 1 et 2.

## Guide de lecture

### Le projet, bloc par bloc de la grille

| Ce que vous cherchez | Où le trouver |
|---|---|
| Démarrer et essayer le projet | [Essayer en 5 minutes](#essayer-en-5-minutes) : trois commandes, des comptes de démonstration et un parcours guidé |
| Specs des features | `gearshare/docs/features/<feature>/fiche.md` (tableau [Features](#features)) |
| Instructions projet données à l'agent | [`AGENTS.md`](gearshare/AGENTS.md), skill et agents dans [`.github/`](.github) |
| Plans validés | `gearshare/docs/features/<feature>/plan.md` |
| Documents de review | `gearshare/docs/features/<feature>/revue.md` (checklist, défauts, décisions, mutations) |
| Traces de prompts et itérations | `gearshare/docs/features/<feature>/prompts.md` |
| API, schéma, migrations, auth, erreurs | [Routes du backend](#routes-du-backend), `gearshare/backend/app/`, `gearshare/backend/alembic/versions/` |
| Tests | [Tests](#tests) : `docker compose exec backend pytest` (215 tests) |
| Pull requests et reviews | Onglet *Pull requests* du dépôt : une PR par feature, chacune avec sa revue |
| Retour d'expérience | [`docs/retour-experience.md`](gearshare/docs/retour-experience.md) |

### Les livrables des TP

Chaque TP a son dossier dans [`tp/`](tp) : les documents demandés y sont rangés, et un README
indique où se trouve le code, qui fait partie du projet dans `gearshare/`. Chaque TP est aussi
marqué par un tag Git (`git checkout TP3`, par exemple) qui montre le dépôt à la fin de la séance.

| TP | Dossier | Tag |
|---|---|---|
| TP1 : API | [`tp/tp1-api/`](tp/tp1-api) : [`SPEC-reservations.md`](tp/tp1-api/SPEC-reservations.md), [`REVIEW.md`](tp/tp1-api/REVIEW.md) | `TP1` |
| TP2 : tests | [`tp/tp2-tests/`](tp/tp2-tests) : [`TESTS.md`](tp/tp2-tests/TESTS.md) | `TP2` |
| TP3 : PostgreSQL | [`tp/tp3-db/`](tp/tp3-db) : schéma, requêtes, mesures, review du schéma | `TP3` |
| TP4.1 : frontend | [`tp/tp4.1-frontend/`](tp/tp4.1-frontend) | `TP4.1` |
| TP4.2 : backend en couches | [`tp/tp4.2-backend-db/`](tp/tp4.2-backend-db) : choix et reviews des migrations, review des couches, cas de chevauchement | `TP4.2` |
| TP5 : authentification | [`tp/tp5-auth/`](tp/tp5-auth) | `TP5` |
| TP6 : développement agentique | [`tp/tp6-agentique/`](tp/tp6-agentique) | — |

## Démarrer

Prérequis : Docker Desktop lancé. Toutes les commandes se lancent depuis le dossier du projet,
`gearshare/`.

```bash
cd gearshare
cp .env.example .env
docker compose up --build
```

`.env` contient la configuration (identifiants de la base, URL de connexion, secret JWT). Il
n'est jamais commité : seul `.env.example`, qui documente les variables attendues, l'est.
Remplacez la valeur factice de `JWT_SECRET` par un vrai secret : `openssl rand -hex 32`.

Pour essayer avec des données toutes prêtes : `docker compose exec backend python -m app.demo`
(voir [Essayer en 5 minutes](#essayer-en-5-minutes)). On peut aussi créer un compte depuis le
site (« Créer un compte ») ou par l'API (`POST /auth/register`).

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
cd gearshare
docker compose exec backend pytest --cov=app --cov-report=term-missing
```

Les tests tournent sur une base PostgreSQL dédiée, `gearshare_test` (créée au premier démarrage
par `db/init/01-base-de-test.sql`), reconstruite par les migrations à chaque lancement, avec une
transaction annulée après chaque test. Détails : [`TESTS.md`](tp/tp2-tests/TESTS.md).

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
| `GET /` | Accueil : ce qu'est GearShare, comment ça marche, où trouver quoi |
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
- aucune règle métier, aucune vérification de dates : c'est le backend qui valide ; la page d'un
  objet n'affiche que les actions permises à la personne connectée (« Clôturer » au
  propriétaire, l'avis à l'emprunteur tant qu'il ne l'a pas laissé), mais le backend refuse
  quand même tout le reste (`403`/`409`) ;
- dates (`05/01/2027`) et statuts (« En cours », « Terminée ») affichés en français par deux
  filtres Jinja (`frontend/app/templating.py`) ; l'API garde ses valeurs techniques ;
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
README.md                 # cette page : guide de lecture, démarrage, routes
.github/                  # skill fiche-feature, agents planificateur et relecteur (TP6)
gearshare/                # LE PROJET : toutes les commandes se lancent ici
├── backend/
│   ├── alembic/versions/     # migrations, relues et testées en aller-retour
│   ├── alembic.ini           # sqlalchemy.url vide : l'URL vient de l'environnement
│   ├── app/
│   │   ├── main.py           # application, traduction exceptions métier → codes HTTP
│   │   ├── core/             # config.py, exceptions.py, security.py (hachage, JWT)
│   │   ├── db/session.py     # engine et fabrique de sessions
│   │   ├── api/deps.py       # get_db, get_current_user, services injectés
│   │   ├── models/           # modèles SQLAlchemy (user, item, reservation, avis)
│   │   ├── schemas/          # contrats Pydantic de l'API
│   │   ├── repositories/     # requêtes, aucun commit()
│   │   ├── services/         # règles métier, aucune notion d'HTTP
│   │   ├── routers/          # routes : traduction HTTP ↔ service
│   │   └── demo.py           # données de démonstration (python -m app.demo)
│   ├── tests/                # suite pytest sur la base de test (un fichier par sujet)
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── main.py           # application, fichiers statiques, page d'erreur globale
│   │   ├── api_client.py     # le SEUL module qui appelle le backend
│   │   ├── auth.py           # lecture du cookie access_token, COOKIE_SECURE
│   │   ├── templating.py     # configuration Jinja2, filtres date_fr et statut
│   │   ├── routers/          # auth, items, reservations, historique : routes de pages
│   │   ├── templates/        # base, accueil, erreur, auth/, items/, historique
│   │   └── static/style.css
│   ├── Dockerfile
│   └── requirements.txt
├── db/init/                  # scripts joués au premier démarrage de PostgreSQL (base de test)
├── docs/
│   ├── features/             # une feature = fiche.md, plan.md, revue.md, prompts.md
│   │   ├── avis/
│   │   ├── historique/
│   │   └── note-emprunteur/
│   ├── templates/            # modèles de fiche et de plan (TP6)
│   └── retour-experience.md  # où l'agent s'est trompé, comment je l'ai vu, ce que j'ai corrigé
├── AGENTS.md                 # instructions communes à tout agent de code (TP6)
├── docker-compose.yml        # services db, migrate, backend, frontend
└── .env.example              # variables attendues (copier en .env)
tp/                       # un dossier par TP : livrables, et où trouver le code (README.md = index)
├── tp1-api/              # SPEC-reservations.md (spec donnée à l'agent), REVIEW.md (review du code généré)
├── tp2-tests/            # TESTS.md : stratégie de test du backend
├── tp3-db/               # PostgreSQL seul (schéma, requêtes, index), voir son README
├── tp4.1-frontend/       # README : le frontend séparé, et où le trouver
├── tp4.2-backend-db/     # choix et reviews des migrations, review des couches, chevauchement
├── tp5-auth/             # README : comptes, JWT, autorisations, et où les trouver
└── tp6-agentique/        # README : AGENTS.md, skill, agents, première feature
```

## Features

Chaque feature suit le même parcours : fiche, plan validé, implémentation étape par étape, revue,
pull request. Les instructions communes aux agents de code sont dans [`AGENTS.md`](gearshare/AGENTS.md).

| Feature | Fiche | Plan | Revue | Prompts |
|---|---|---|---|---|
| Avis sur les prêts terminés | [fiche](gearshare/docs/features/avis/fiche.md) | [plan](gearshare/docs/features/avis/plan.md) | [revue](gearshare/docs/features/avis/revue.md) | [prompts](gearshare/docs/features/avis/prompts.md) |
| Historique de mes prêts | [fiche](gearshare/docs/features/historique/fiche.md) | [plan](gearshare/docs/features/historique/plan.md) | [revue](gearshare/docs/features/historique/revue.md) | [prompts](gearshare/docs/features/historique/prompts.md) |
| Le prêteur note l'emprunteur | [fiche](gearshare/docs/features/note-emprunteur/fiche.md) | [plan](gearshare/docs/features/note-emprunteur/plan.md) | [revue](gearshare/docs/features/note-emprunteur/revue.md) | [prompts](gearshare/docs/features/note-emprunteur/prompts.md) |

Ce que l'agent a bien ou mal fait, et comment je m'en suis aperçue :
[`docs/retour-experience.md`](gearshare/docs/retour-experience.md).
