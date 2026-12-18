# Plan d'implémentation — Le prêteur note l'emprunteur

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (noter l'emprunteur d'un prêt terminé), US-02 (voir
  la réputation des emprunteurs de mon matériel).
- Hors plan : réputation visible par l'emprunteur lui-même ou sur la fiche de l'objet,
  modification d'une note, blocage des réservations (voir la fiche, sections 5 et 8).

## 2. Décisions retenues

- Décisions de la fiche (section 7) : même table `avis` avec une colonne `cible` ; notation et
  réputation dans « Mon historique » ; réputation visible des seuls prêteurs ; note de 1 à 5 et
  commentaire facultatif.
- **Base** : colonne `cible` (`'objet'` ou `'emprunteur'`), `NOT NULL`, avec
  `CHECK avis_cible_valide`. Le `UNIQUE avis_reservation_id_unique` est remplacé par
  `UNIQUE avis_reservation_cible_unique (reservation_id, cible)`. Cet index commence par
  `reservation_id` : la clé étrangère reste indexée.
- **Migration écrite à la main** (`--autogenerate` ne voit pas les `CHECK`). Les avis existants
  reçoivent `cible = 'objet'`, puis la valeur par défaut est retirée : le code doit toujours dire
  quelle est la cible.
- **Route** : `POST /reservations/{id}/note-emprunteur`, même corps que l'avis (`AvisCreate`),
  réponse `AvisRead` (qui gagne le champ `cible`). Codes : 201, 401, 403, 404, 409, 422.
- **Règle** : `AvisService.noter_emprunteur` vérifie dans l'ordre : réservation existante (404),
  auteur = propriétaire de l'objet (403), prêt terminé (409), pas déjà noté (409). C'est
  l'autorisation inverse de `AvisService.creer`.
- **Lecture** : `GET /auth/me/prets` renvoie `PretRead` = `ReservationHistoriqueRead` +
  `emprunteur_note_moyenne` (arrondie à une décimale, `None` sans note), `emprunteur_nb_notes`,
  `emprunteur_deja_note` (ce prêt-ci est-il déjà noté). Les réputations de tous les emprunteurs
  de la liste sont calculées en **une** requête d'agrégat (`GROUP BY borrower_id`), et les prêts
  déjà notés en **une** autre : pas de N+1.
- **Réputation d'un objet** : `reputation_item` ne compte plus que `cible = 'objet'`.

## 3. Étapes

### Étape 1 — La cible d'un avis (base)

- **Objectif** : un même prêt peut porter un avis sur l'objet et une note sur l'emprunteur, une
  seule fois chacun ; tout le reste de l'application se comporte comme avant.
- **Fichiers touchés** :
  - `backend/alembic/versions/<rev>_cible_des_avis.py` (nouveau)
  - `backend/app/models/avis.py` (`cible`, contraintes dans `__table_args__`)
  - `backend/app/repositories/avis.py` (`get_par_reservation(…, cible)`, filtre de
    `reputation_item`)
  - `backend/app/services/avis.py` (`creer` écrit `cible = 'objet'`)
  - `backend/app/schemas/avis.py` (`AvisRead.cible`)
  - `backend/tests/test_avis.py` (tests des contraintes adaptés)
- **Tests à écrire** : la base accepte un avis de chaque cible sur un prêt, refuse deux avis de
  même cible, refuse une cible inconnue.
- **Vérification** :

  ```bash
  docker compose run --rm migrate
  docker compose exec backend pytest
  docker compose exec backend alembic check
  ```

  Plus l'aller-retour `downgrade -1` / `upgrade head` sur une base qui contient un avis.

### Étape 2 — Noter l'emprunteur (métier et API)

- **Objectif** : le propriétaire de l'objet note l'emprunteur d'un prêt terminé.
- **Fichiers touchés** :
  - `backend/app/services/avis.py` (`noter_emprunteur`)
  - `backend/app/repositories/item.py` si besoin d'accéder au propriétaire (sinon via
    `reservation.item`)
  - `backend/app/routers/reservations.py` (route)
  - `backend/tests/test_note_emprunteur.py` (nouveau)
- **Tests à écrire** : `test_ac_01_1` à `test_ac_01_8`, `test_ac_02_4`.
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k "note_emprunteur"
  ```

### Étape 3 — La réputation dans mes prêts (API)

- **Objectif** : `GET /auth/me/prets` donne, pour chaque prêt, la réputation de l'emprunteur et
  si le prêt est déjà noté.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py` (`PretRead`)
  - `backend/app/repositories/avis.py` (`reputations_emprunteurs`, `reservations_notees`)
  - `backend/app/services/avis.py` (`reputations_emprunteurs`, `reservations_notees`)
  - `backend/app/routers/auth.py` (`mes_prets` assemble `PretRead`)
  - `backend/tests/test_note_emprunteur.py`
- **Tests à écrire** : `test_ac_02_1`, `test_ac_02_2`, `test_ac_02_3`, `test_ac_02_5`.
- **Vérification** : tests, puis `SQL_ECHO=true` et comptage des requêtes de
  `GET /auth/me/prets` (indépendant du nombre de prêts).

### Étape 4 — Noter depuis « Mon historique » (frontend)

- **Objectif** : dans la section des prêts, la réputation à côté du nom de l'emprunteur, et un
  formulaire de note sur chaque prêt terminé pas encore noté.
- **Fichiers touchés** :
  - `frontend/app/api_client.py` (`noter_emprunteur`, jeton en paramètre)
  - `frontend/app/routers/historique.py` (`POST /reservations/{id}/note-emprunteur`, puis
    `303` vers `/historique` ; `403`/`409`/`422` → page réaffichée avec les messages)
  - `frontend/app/templates/historique.html`
- **Tests à écrire** : aucun (pas de tests du frontend dans le projet) ; recette manuelle.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_le_preteur_note_l_emprunteur_d_un_pret_termine` | 2 |
| AC-01.2 | `test_ac_01_2_noter_refuse_sans_connexion` | 2 |
| AC-01.3 | `test_ac_01_3_l_emprunteur_et_un_tiers_ne_peuvent_pas_noter` | 2 |
| AC-01.4 | `test_ac_01_4_pret_pas_termine_refuse` | 2 |
| AC-01.5 | `test_ac_01_5_une_seule_note_par_pret` | 2 |
| AC-01.6 | `test_ac_01_6_note_invalide_refusee` | 2 |
| AC-01.7 | `test_ac_01_7_pret_introuvable` | 2 |
| AC-01.8 | `test_ac_01_8_avis_et_note_coexistent_sur_un_pret` | 2 |
| AC-02.1 | `test_ac_02_1_je_vois_la_reputation_de_l_emprunteur` | 3 |
| AC-02.2 | `test_ac_02_2_emprunteur_sans_note` | 3 |
| AC-02.3 | `test_ac_02_3_je_vois_si_le_pret_est_deja_note` | 3 |
| AC-02.4 | `test_ac_02_4_notes_d_objet_et_d_emprunteur_ne_se_melangent_pas` | 2 |
| AC-02.5 | `test_ac_02_5_prets_refuses_sans_connexion` | 3 |

## 5. Migration et retour arrière

- `upgrade` : ajoute `cible` avec la valeur par défaut `'objet'` (les avis existants deviennent
  des avis sur l'objet), retire la valeur par défaut, ajoute le `CHECK`, remplace le `UNIQUE`.
  Aucune donnée perdue.
- `downgrade` : **supprime les notes d'emprunteurs** (l'ancienne contrainte n'admet qu'un avis
  par réservation), puis rétablit l'ancien `UNIQUE` et retire la colonne. C'est la seule perte
  possible, et elle ne concerne que les données de cette feature.

## 6. Recette manuelle

1. Alice publie un objet ; Bob le réserve. Alice clôture le prêt.
2. Connectée en Alice : dans « Mon historique », le prêt montre « Bob — pas encore de note » et un
   formulaire de note. Une note de 9 est refusée avec un message. Une note de 4 est acceptée, le
   formulaire disparaît, et Bob affiche « 4.0 / 5 (1 note) ».
3. Bob laisse son avis sur l'objet (5) : la note de l'objet affiche 5.0 / 5, sans compter la
   note de Bob comme emprunteur.
4. Connecté en Bob : la section « Mes emprunts » n'affiche aucune note sur lui.
