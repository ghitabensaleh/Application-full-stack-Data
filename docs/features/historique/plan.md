# Plan d'implémentation — Historique de mes prêts

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (voir mes emprunts), US-02 (voir les prêts de mon
  matériel).
- Hors plan : filtres, export, pagination, restriction de la liste générale des réservations
  (voir la fiche, sections 5 et 8).

## 2. Décisions retenues

- Décisions de la fiche (section 7) : deux routes sous le compte ; tous les statuts ; les 50
  plus récentes ; nom affiché de l'emprunteur seulement.
- **Routes** : `GET /auth/me/emprunts` et `GET /auth/me/prets`, protégées par `CurrentUser`
  (401 sans jeton). Aucun paramètre ne désigne l'utilisateur : il vient du jeton.
- **Représentation** : `ReservationHistoriqueRead` = `id`, `date_debut`, `date_fin`, `statut`,
  `item` (`id`, `titre`), `emprunteur` (`id`, `display_name`, jamais l'email).
- **Ordre** : `date_debut` décroissante, puis `id` décroissant ; `LIMIT 50`.
- **Requêtes** : objet et emprunteur chargés par `selectinload`, pour éviter un N+1 à la
  sérialisation (leçon de la séance 4).
- **Pas de migration** : aucune donnée nouvelle.

## 3. Étapes

### Étape 1 — Mes emprunts (API)

- **Objectif** : `GET /auth/me/emprunts` renvoie les réservations dont l'utilisateur connecté est
  l'emprunteur.
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py` (`ReservationHistoriqueRead`, `ItemResume`)
  - `backend/app/repositories/reservation.py` (`lister_emprunts`)
  - `backend/app/services/reservation.py` (`historique_emprunts`)
  - `backend/app/routers/auth.py` (route)
  - `backend/tests/test_historique.py` (nouveau)
- **Tests à écrire** : `test_ac_01_1` à `test_ac_01_4`.
- **Critères d'acceptation couverts** : AC-01.1 à AC-01.4
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k ac_01
  ```

### Étape 2 — Mes prêts (API)

- **Objectif** : `GET /auth/me/prets` renvoie les réservations faites sur le matériel de
  l'utilisateur connecté.
- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py` (`lister_prets` : jointure sur l'objet, filtre
    sur son propriétaire)
  - `backend/app/services/reservation.py` (`historique_prets`)
  - `backend/app/routers/auth.py` (route)
  - `backend/tests/test_historique.py`
- **Tests à écrire** : `test_ac_02_1` à `test_ac_02_4`.
- **Critères d'acceptation couverts** : AC-02.1 à AC-02.4
- **Vérification** :

  ```bash
  docker compose exec backend pytest -k ac_02
  ```

### Étape 3 — Page « Mon historique » (frontend)

- **Objectif** : une page qui affiche les deux listes, accessible depuis la barre de navigation
  quand on est connecté.
- **Fichiers touchés** :
  - `frontend/app/api_client.py` (`historique_emprunts`, `historique_prets`, jeton en paramètre)
  - `frontend/app/routers/historique.py` (nouveau), `frontend/app/main.py` (inclusion)
  - `frontend/app/templates/historique.html` (nouveau), `frontend/app/templates/base.html`
    (lien)
- **Changements** : sans jeton, le backend répond 401 et le gestionnaire global renvoie vers la
  connexion avec `suivant=/historique` ; listes vides → « Aucun emprunt » / « Aucun prêt ».
- **Tests à écrire** : aucun (pas de tests du frontend dans le projet) ; recette manuelle.
- **Vérification** : recette manuelle ci-dessous.

## 4. Traçabilité critères → tests

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_je_vois_mes_emprunts_les_plus_recents_d_abord` | 1 |
| AC-01.2 | `test_ac_01_2_je_ne_vois_pas_les_emprunts_des_autres` | 1 |
| AC-01.3 | `test_ac_01_3_emprunts_refuses_sans_connexion` | 1 |
| AC-01.4 | `test_ac_01_4_aucun_emprunt` | 1 |
| AC-02.1 | `test_ac_02_1_je_vois_les_prets_de_mon_materiel` | 2 |
| AC-02.2 | `test_ac_02_2_je_ne_vois_pas_les_prets_du_materiel_des_autres` | 2 |
| AC-02.3 | `test_ac_02_3_prets_refuses_sans_connexion` | 2 |
| AC-02.4 | `test_ac_02_4_aucun_pret` | 2 |

## 5. Migration et retour arrière

- Aucune migration. Pour annuler la feature : revenir sur la PR (revert) ; aucune donnée à
  reprendre.

## 6. Recette manuelle

1. Créer deux comptes (Alice, Bob). Alice publie deux objets ; Bob les réserve, puis annule l'une
   des réservations.
2. Connecté en Bob : « Mon historique » montre ses deux emprunts (dont l'annulée), le plus récent
   en premier, et « Aucun prêt ».
3. Connecté en Alice : « Mon historique » montre « Aucun emprunt » et ses deux prêts, avec le nom
   « Bob ».
4. Déconnecté : `/historique` renvoie vers la page de connexion, puis revient sur l'historique
   après connexion.
