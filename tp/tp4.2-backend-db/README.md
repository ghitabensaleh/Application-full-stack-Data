# tp4.2-backend-db — Backend en couches sur PostgreSQL (TP4.2)

Le TP4.2 remplace le stockage en mémoire par PostgreSQL : SQLAlchemy 2.0, migrations Alembic,
architecture en couches (routers → services → repositories → models), Compose à trois services.

Les **documents** demandés par le TP sont dans ce dossier ; le **code** fait partie du projet,
dans `gearshare/`. Pour voir le dépôt exactement à la fin de la séance : `git checkout TP4.2`.

## Les documents du TP

| Document | Contenu |
|---|---|
| [`choix-migrations.md`](choix-migrations.md) | Comment appliquer les migrations au démarrage : le choix d'un service `migrate` dédié (étape 6.2) |
| [`review-migrations.md`](review-migrations.md) | Relecture de la migration initiale, piège du renommage, exceptions, N+1 et contrat de l'API |
| [`review-couches.md`](review-couches.md) | Review de la verticale `reservations` en couches, fichier par fichier (étape 7.4) |
| [`cas-tests-chevauchement.md`](cas-tests-chevauchement.md) | La condition de chevauchement des réservations, et les cas testés (étape 7.3) |

## Ce qui a été fait

| Étape | Résultat | Où |
|---|---|---|
| 0 et 1 | Configuration par variables d'environnement, session SQLAlchemy | [`core/config.py`](../../gearshare/backend/app/core/config.py), [`db/session.py`](../../gearshare/backend/app/db/session.py) |
| 2 | Modèles fidèles au schéma de la séance 3 | [`models/`](../../gearshare/backend/app/models) |
| 3 | Alembic branché sur la configuration, migration initiale relue | [`alembic/versions/`](../../gearshare/backend/alembic/versions) |
| 4, 5 et 7 | Verticales `items` et `reservations` en couches, N+1 corrigé | [`repositories/`](../../gearshare/backend/app/repositories), [`services/`](../../gearshare/backend/app/services), [`routers/`](../../gearshare/backend/app/routers) |
| 6 | Compose à trois services, migrations par un service `migrate` | [`docker-compose.yml`](../../gearshare/docker-compose.yml) |
| — | Tests sur une base PostgreSQL dédiée, une transaction annulée par test | [`tests/conftest.py`](../../gearshare/backend/tests/conftest.py), [`db/init/`](../../gearshare/db/init) |

## Vérifier

```bash
cd gearshare
docker compose exec backend pytest
docker compose exec backend alembic check                 # modèles et migrations alignés
docker compose exec backend alembic downgrade base && docker compose exec backend alembic upgrade head
```
