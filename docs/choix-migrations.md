# Comment appliquer les migrations au démarrage (TP4.2, étape 6.2)

## Choix : un service `migrate` dédié (option 2)

```yaml
migrate:
  build: ./backend
  env_file: .env
  depends_on:
    db:
      condition: service_healthy
  command: alembic upgrade head

backend:
  depends_on:
    migrate:
      condition: service_completed_successfully
```

Ordre obtenu au premier `docker compose up` (vérifié après un `down -v`) : `db` healthy →
`migrate` (migration initiale appliquée) → `migrate` s'arrête avec le code 0 → `backend` et
`frontend` démarrent. `alembic_version` vaut alors la dernière révision.

## Les quatre questions

**1. Que se passe-t-il au deuxième `docker compose up`, quand la base est déjà à jour ?**
`migrate` redémarre, `alembic upgrade head` ne trouve rien à appliquer (seulement « Context impl
PostgresqlImpl »), puis `migrate` s'arrête avec le code 0 et le backend démarre. Quelques secondes de plus, sans effet sur
les données. Avec un `entrypoint.sh`, on aurait le même comportement, mais à chaque démarrage du
backend.

**2. Si une migration échoue, que voit-on ? Le backend démarre-t-il quand même ?**
Testé avec une migration volontairement fausse (`ADD COLUMN … NOT NULL` sur une table non vide) :

- `docker compose up` affiche `service "migrate" didn't complete successfully: exit 1` ;
- `docker compose ps -a` : `migrate` en `Exited (1)`, `backend` et `frontend` en **`Created`**,
  jamais démarrés ;
- `docker compose logs migrate` donne l'erreur exacte (`NotNullViolation … column "categorie"`) ;
- la migration est annulée en entier (DDL transactionnel) : `alembic_version` n'a pas bougé.

Donc **non, le backend ne démarre pas** sur une base à moitié migrée, et l'erreur se lit dans un
service à part. Une fois la migration retirée, un nouveau `up` a tout démarré normalement.

Nuance observée : si la pile tourne déjà et qu'on relance `up` avec une migration fausse, le
backend **déjà démarré** n'est pas arrêté. La garantie porte sur le démarrage, pas sur un conteneur
qui tourne déjà.

**3. Trois instances du backend en même temps, sur une base pas encore migrée ?**
Avec un `entrypoint.sh`, chaque instance lancerait `alembic upgrade head` en même temps. Elles
entreraient en concurrence sur les mêmes `CREATE TABLE`, et au mieux certaines échoueraient. Avec
un service `migrate`, la migration s'exécute **une seule fois**, avant que les instances ne
démarrent : le nombre d'instances du backend n'a plus d'importance (pas testé en local, le port
8000 publié empêchant plusieurs instances).

**4. Le backend tourne en `--reload` : l'option fonctionne-t-elle toujours ?**
Oui. `--reload` ne redémarre que le processus uvicorn du conteneur `backend`, pas `migrate`. En
contrepartie, une **nouvelle** migration n'est pas appliquée par un simple reload : il faut
relancer `docker compose up` (ou `docker compose run --rm migrate`). Avec un `entrypoint.sh`, ce
serait pareil, puisque `--reload` ne rejoue pas l'entrypoint.

## Justification

Le service `migrate` sépare les responsabilités : la migration se lance, échoue et se lit dans les
logs indépendamment de l'API, ne s'exécute qu'une fois quel que soit le nombre d'instances du
backend, et empêche l'API de démarrer sur un schéma incomplet (`service_completed_successfully`).
Le coût est un service de plus dans le `docker-compose.yml`, ce qui est acceptable.
