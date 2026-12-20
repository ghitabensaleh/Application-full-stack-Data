# Review du schéma v2 (TP3, étape 6)

## Règle par règle : quel mécanisme la garantit ?

| Règle | Mécanisme |
|---|---|
| 1. Avis après une réservation `terminee`, note entière 1 à 5, commentaire optionnel | `note SMALLINT NOT NULL` + `CHECK (note BETWEEN 1 AND 5)`, `commentaire TEXT` nullable. **« Seulement si `terminee` » : non garanti par la base** (voir plus bas). |
| 2. Un avis est lié à exactement une réservation, une réservation a au plus un avis | `reservation_id NOT NULL` + clé étrangère (exactement une) + `UNIQUE (reservation_id)` (au plus un) |
| 3. Tags plusieurs-à-plusieurs, libellé unique en minuscules | Table de liaison `item_tags` avec clé primaire composite ; `UNIQUE (libelle)` + `CHECK (libelle = lower(libelle))` |
| 4. Pas deux réservations actives qui se chevauchent sur un même item | Contrainte d'exclusion `EXCLUDE USING gist (item_id WITH =, daterange(date_debut, date_fin) WITH &&) WHERE (statut = 'active')` |

## Grille de review

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Chaque table a une clé primaire | OK | `avis` et `tags` ont un `BIGSERIAL PRIMARY KEY`, `item_tags` une clé composite. |
| Les clés étrangères sont déclarées avec `REFERENCES` | OK | — |
| Les `ON DELETE` sont explicites et cohérents avec le métier | OK | Tous écrits explicitement dans la v2 : `CASCADE` partout, car un avis sans réservation ou une liaison sans item ou sans tag n'a pas de sens. |
| La règle « un seul avis par réservation » est garantie par une contrainte `UNIQUE` | OK | `avis_reservation_unique`, vérifiée par `tests-contraintes.sql` (cas 2). |
| La note est bornée par un `CHECK (note BETWEEN 1 AND 5)` | OK | `avis_note_bornee`, et `SMALLINT` plutôt que `NUMERIC` pour imposer une note entière. |
| La table de liaison item/tag a une clé primaire composite | OK | `item_tags_pk (item_id, tag_id)` : le même tag ne peut pas être posé deux fois sur un item (cas 6). |
| Le libellé de tag est `UNIQUE` | **KO puis corrigé** | `UNIQUE` seul laisse passer `velo` et `Velo`, qui sont deux valeurs différentes. Ajout du `CHECK (libelle = lower(libelle))` pour que « en minuscules » soit garanti, et pas seulement espéré (cas 5). |
| Les contraintes sont nommées | OK | Toutes, y compris la clé primaire composite. Les clés primaires simples gardent le nom automatique `<table>_pkey`. |
| Des index existent sur les clés étrangères | **KO puis corrigé** | La v1 n'en avait aucun : PostgreSQL n'indexe pas les clés étrangères tout seul. Ajout de `idx_items_owner_id`, `idx_reservations_item_id`, `idx_reservations_borrower_id`, `idx_item_tags_tag_id`. `avis.reservation_id` est déjà indexé par son `UNIQUE`, et `item_tags.item_id` par la clé primaire composite (première colonne). |
| Le non-chevauchement est réellement garanti (contrainte) ou explicitement laissé à l'applicatif | OK | Garanti en base par `reservations_sans_chevauchement` (extension `btree_gist`). Un contrôle applicatif « je cherche un chevauchement, puis j'insère » laisse passer deux requêtes simultanées : les deux voient le créneau libre, et les deux insèrent. La contrainte, elle, tient même dans ce cas. Seules les réservations `active` sont concernées, et la plage est semi-ouverte `[debut, fin)`, donc des réservations bout à bout restent possibles (contre-épreuves de `tests-contraintes.sql`). |
| Aucun type flottant pour un montant, aucun `TIMESTAMP` sans fuseau | OK | `tarif_jour NUMERIC(8, 2)`, tous les horodatages en `TIMESTAMPTZ`. |

## Ce que la base ne garantit pas (laissé à l'application)

- **Avis seulement après une réservation `terminee`.** Un `CHECK` ne peut lire que la ligne
  insérée, pas le statut d'une autre table. Il faudrait un trigger. Je préfère vérifier cette
  règle dans le service de l'API (séance 4), où l'erreur peut être renvoyée proprement au client.
  Il faudra aussi y vérifier que l'auteur de l'avis est bien l'emprunteur.
- **L'item réservé doit être `disponible`.** Ce n'est pas demandé, mais c'est la même famille de
  règle inter-tables.

## Suppression d'un utilisateur (question de l'étape 2)

Ce que j'ai observé avec le schéma du sujet (`borrower_id` sans `ON DELETE`) : `DELETE FROM users
WHERE id = 2` est refusé par `reservations_borrower_fk`, parce que Bob a emprunté le Vélo de ville.
Rien n'est supprimé, pas même ses 2 items.

Avec `borrower_id ... ON DELETE CASCADE`, la suppression de Bob efface **les 3 réservations** :

| Réservation perdue | Qui la perd | Chemin de la cascade |
|---|---|---|
| 1 — Vélo de ville, emprunté par Bob | Alice (historique de prêt de son vélo) | `reservations_borrower_fk` |
| 2 — Tente 2 places, empruntée par Alice | Alice (son propre historique d'emprunt) | `items_owner_fk` (la tente de Bob disparaît) puis `reservations_item_fk` |
| 3 — Appareil photo, emprunté par Chloé | Chloé | `items_owner_fk` puis `reservations_item_fk` |

**Décision pour GearShare :** supprimer un compte ne doit pas effacer l'historique des autres
utilisateurs, ni dans un sens ni dans l'autre. On garde donc `borrower_id` **sans** cascade : la
base refuse de supprimer un emprunteur qui a un historique. La suppression d'un compte sera, côté
application, une **désactivation avec anonymisation** (email et nom remplacés, items passés à
`disponible = FALSE`) plutôt qu'un `DELETE`. Le `ON DELETE CASCADE` de `items.owner_id`, imposé par
le sujet, reste dangereux pour cette raison : il n'est sans risque que si on ne supprime jamais
physiquement un utilisateur.
