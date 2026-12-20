# tp3-db — PostgreSQL en pratique (TP3)

Base PostgreSQL 16 seule, sans Python : schéma, données, requêtes, transactions, index.

## Démarrer

```bash
docker compose up -d
docker compose ps                                   # db doit être "healthy"
docker compose exec db psql -U gearshare -d gearshare
```

Les scripts de `sql/init/` ne sont joués qu'au premier démarrage, sur un volume vide. Pour tout
reconstruire : `docker compose down -v && docker compose up -d`.

| Fichier | Rôle |
|---|---|
| `sql/init/01-schema.sql` | Tables `users`, `items`, `reservations` et leurs contraintes |
| `sql/init/02-seed.sql` | Données de démonstration (3 utilisateurs, 4 items, 3 réservations) |
| `sql/init/03-schema-v2.sql` | Avis, tags, non-chevauchement, index des clés étrangères |
| `sql/requetes.sql` | Les 8 requêtes de l'étape 3, avec leur résultat |
| `sql/tests-contraintes.sql` | Insertions qui doivent échouer, et pourquoi |
| `MESURES.md` | `EXPLAIN ANALYZE` avant et après index |
| `REVIEW-schema.md` | Review du schéma v2 et décision sur la suppression d'un compte |

## Étape 2 — Les contraintes refusent les données incohérentes

| Tentative | Erreur | Contrainte |
|---|---|---|
| Deuxième utilisateur `alice@esiee.fr` | `duplicate key value violates unique constraint` | `users_email_unique` |
| Item avec `owner_id = 999` | `violates foreign key constraint` | `items_owner_fk` |
| Item à tarif négatif | `violates check constraint` | `items_tarif_positif` |
| Réservation qui finit avant de commencer | `violates check constraint` | `dates_coherentes` |
| Statut `en_attente_peut_etre` | `violates check constraint` | `statut_valide` |
| `DELETE` de Bob | `update or delete on table "users" violates foreign key constraint ... on table "reservations"` | `reservations_borrower_fk` |

Ces noms sont ceux qu'on interceptera en Python (séance 4) pour renvoyer un `409` au lieu d'un
`500`. Les conséquences de la suppression d'un utilisateur sont analysées dans `REVIEW-schema.md`.

## Étape 4 — Transactions

**Isolation** (deux sessions, A modifie le tarif du Vélo de ville à 99.00) :

| Moment | Ce que voit A | Ce que voit B |
|---|---|---|
| Pendant la transaction de A | 99.00 | 8.50 |
| Après `ROLLBACK` dans A | 8.50 | 8.50 |
| Après `COMMIT` dans A | 99.00 | 99.00 |

B ne voit jamais une modification non validée : c'est le niveau `READ COMMITTED` par défaut de
PostgreSQL (pas de lecture sale).

**Atomicité** (réservation valide de Chloé, vélo passé indisponible, réservation invalide, `COMMIT`) :

- l'insertion invalide échoue sur `reservations_borrower_fk` ;
- toute commande suivante est refusée : `current transaction is aborted, commands ignored until
  end of transaction block` ;
- `COMMIT` répond **`ROLLBACK`** : la transaction est annulée en entier ;
- résultat : la réservation de novembre n'existe pas, et le vélo est toujours disponible.

Tout ou rien : c'est ce qu'il faudra reproduire avec la session SQLAlchemy en séance 4
(`rollback()` après une erreur).
