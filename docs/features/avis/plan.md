# Plan d'implémentation — Avis sur les prêts terminés

**Fiche** : [fiche.md](fiche.md)
**Statut** : livré

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (clôturer un prêt), US-02 (laisser un avis),
  US-03 (voir la réputation).
- Hors plan : modification d'un avis, notation de l'emprunteur, modération, clôture
  automatique, liste des commentaires (voir la fiche, sections 5 et 8).

## 2. Décisions retenues

- Décisions de la fiche (section 7) : clôture explicite par le prêteur ; avis par l'emprunteur
  seul, un par réservation, non modifiable ; note entière 1 à 5, commentaire optionnel ;
  réputation calculée à la lecture.
- **Clôture** : même route que l'annulation, `PATCH /reservations/{id}` avec
  `{"statut": "terminee"}`. Le schéma `ReservationUpdate` accepte désormais `annulee` ou
  `terminee` ; le service choisit la règle selon le statut demandé.
- **Avis** : `POST /reservations/{id}/avis` → `201`. L'auteur est l'emprunteur de la réservation,
  tiré du jeton ; il n'est pas stocké (il se déduit de la réservation).
- **Réputation** : `GET /items/{id}` renvoie en plus `note_moyenne` (nombre arrondi à une
  décimale, `null` sans avis) et `nb_avis`. `GET /items` (liste) n'est pas modifié : pas de
  requête d'agrégat par ligne de liste.
- **Codes** : 401 non connecté, 403 pas le droit (`AccesRefuse`), 404 introuvable, 409 statut
  incompatible ou doublon (`ConflitMetier`), 422 note invalide (schéma Pydantic).
- **Doublon** : vérifié par le service (message clair, 409) et garanti par la contrainte
  `UNIQUE` sur `avis.reservation_id`.

## 3. Étapes

### Étape 1 — Prérequis : clôturer une réservation

- **Objectif** : le propriétaire du matériel peut passer une réservation active à `terminee`.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py` (`ReservationUpdate.statut` : `annulee` | `terminee`)
  - `backend/app/services/reservation.py` (méthode `cloturer`)
  - `backend/app/routers/reservations.py` (le `PATCH` aiguille selon le statut)
  - `backend/tests/test_avis.py` (nouveau)
- **Changements** : `cloturer(reservation_id, current_user_id)` lève `RessourceIntrouvable`
  si la réservation n'existe pas, `AccesRefuse` si l'utilisateur n'est pas le propriétaire du
  matériel, `ConflitMetier` si la réservation n'est pas `active`.
- **Tests à écrire** : `test_ac_01_1` à `test_ac_01_5` ; adapter le test existant qui refusait
  `{"statut": "terminee"}` en `PATCH`.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.5
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k "ac_01 or reservation"
  ```

### Étape 2 — Table `avis` et migration

- **Objectif** : stocker les avis, avec les règles garanties par la base.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau), `backend/app/models/__init__.py`
  - `backend/alembic/versions/<rev>_table_avis.py` (générée puis relue)
- **Changements** : table `avis` (`id`, `reservation_id`, `note`, `commentaire`, `created_at`) ;
  `avis_reservation_id_fk` vers `reservations.id` en `ON DELETE CASCADE` ;
  `avis_reservation_id_unique` ; `CHECK avis_note_bornee (note BETWEEN 1 AND 5)`.
- **Tests à écrire** : aucun test de contrat à ce stade ; la suite reconstruit la base de test
  par `downgrade base` puis `upgrade head`, ce qui exerce la migration dans les deux sens.
- **Critères d'acceptation couverts** : socle de AC-02.5 et AC-02.6.
- **Vérification** :

  ```bash
  docker compose run --rm backend sh -c "alembic upgrade head && alembic downgrade -1 && alembic upgrade head"
  docker compose exec db psql -U gearshare -d gearshare -c "\d avis"
  ```

### Étape 3 — Laisser un avis (API)

- **Objectif** : `POST /reservations/{id}/avis` crée l'avis de l'emprunteur d'un prêt terminé.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py`, `backend/app/repositories/avis.py`,
    `backend/app/services/avis.py` (nouveaux)
  - `backend/app/api/deps.py` (injection du service)
  - `backend/app/routers/reservations.py` (route de création)
  - `backend/tests/test_avis.py`
- **Changements** : `AvisCreate` (`note: int` de 1 à 5, `commentaire` optionnel ≤ 1000,
  `extra="forbid"`) ; `AvisService.creer` : introuvable → 404, pas l'emprunteur → 403, prêt pas
  `terminee` → 409, avis existant → 409.
- **Tests à écrire** : `test_ac_02_1` à `test_ac_02_7`.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.7
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k ac_02
  ```

### Étape 4 — Réputation sur l'annonce (API)

- **Objectif** : la lecture d'un matériel renvoie sa note moyenne et son nombre d'avis.
- **Fichiers touchés** :
  - `backend/app/schemas/item.py` (`ItemDetail`), `backend/app/repositories/avis.py`
    (agrégat par item), `backend/app/services/item.py`, `backend/app/routers/items.py`,
    `backend/app/api/deps.py`
  - `backend/tests/test_avis.py`
- **Changements** : une requête `AVG`/`COUNT` sur les avis des réservations de l'item.
- **Tests à écrire** : `test_ac_03_1` à `test_ac_03_3`.
- **Critères d'acceptation couverts** : AC-03.1 à AC-03.3
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k ac_03
  ```

### Étape 5 — Frontend

- **Objectif** : clôturer, laisser un avis et voir la réputation depuis la fiche d'un matériel.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`, `frontend/app/routers/reservations.py`,
    `frontend/app/templates/items/detail.html`
- **Changements** : la fiche affiche « Note moyenne : x / 5 (n avis) » ou « Aucun avis pour
  l'instant » ; bouton « Clôturer » sur une réservation active ; formulaire d'avis (note 1 à 5,
  commentaire) sur une réservation terminée ; les refus du backend (403, 409, 422) sont affichés
  en message sur la fiche, Post/Redirect/Get en cas de succès.
- **Tests à écrire** : aucun (pas de tests du frontend dans le projet) ; recette manuelle.
- **Critères d'acceptation couverts** : parcours de recette (section 6).
- **Vérification** : recette manuelle ci-dessous.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_le_proprietaire_cloture_une_reservation_active` | 1 |
| AC-01.2 | `test_ac_01_2_cloture_refusee_sans_connexion` | 1 |
| AC-01.3 | `test_ac_01_3_cloture_refusee_si_pas_proprietaire` | 1 |
| AC-01.4 | `test_ac_01_4_cloture_refusee_si_reservation_pas_active` | 1 |
| AC-01.5 | `test_ac_01_5_cloture_d_une_reservation_inexistante` | 1 |
| AC-02.1 | `test_ac_02_1_l_emprunteur_laisse_un_avis_sur_un_pret_termine` | 3 |
| AC-02.2 | `test_ac_02_2_avis_refuse_sans_connexion` | 3 |
| AC-02.3 | `test_ac_02_3_avis_refuse_si_pas_l_emprunteur` | 3 |
| AC-02.4 | `test_ac_02_4_avis_refuse_si_pret_pas_termine` | 3 |
| AC-02.5 | `test_ac_02_5_second_avis_refuse` | 3 |
| AC-02.6 | `test_ac_02_6_note_invalide_refusee` | 3 |
| AC-02.7 | `test_ac_02_7_avis_sur_une_reservation_inexistante` | 3 |
| AC-03.1 | `test_ac_03_1_l_annonce_affiche_moyenne_et_nombre_d_avis` | 4 |
| AC-03.2 | `test_ac_03_2_annonce_sans_avis` | 4 |
| AC-03.3 | `test_ac_03_3_reputation_visible_sans_connexion` | 4 |

Ajoutés à la revue : `test_la_base_refuse_deux_avis_sur_la_meme_reservation` et
`test_la_base_refuse_une_note_hors_bornes` (contraintes de la table, étape 2), voir
[revue.md](revue.md).

## 5. Migration et retour arrière

- La migration ne fait que créer la table `avis` : aucune donnée existante n'est touchée. Son
  `downgrade()` supprime la table, et donc les avis enregistrés.
- Pour annuler la feature après livraison : revenir sur la PR (revert), puis
  `alembic downgrade -1` si l'on accepte de perdre les avis ; sinon laisser la table en place,
  elle n'est lue par aucun autre code.

## 6. Recette manuelle

1. Créer deux comptes (Alice, prêteuse ; Bob, emprunteur). Alice publie un matériel.
2. Bob le réserve. Sur la fiche, Bob clique « Clôturer » : message de refus (il n'est pas le
   propriétaire).
3. Alice clôture la réservation : elle passe à « terminee ».
4. Bob laisse un avis (note 4, commentaire) : la fiche affiche « 4.0 / 5 (1 avis) ».
5. Bob tente un second avis : message de refus, la moyenne ne change pas.
6. Déconnecté, la fiche montre toujours la note moyenne.
