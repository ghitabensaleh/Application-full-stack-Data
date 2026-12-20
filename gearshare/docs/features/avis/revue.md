# Revue — Avis sur les prêts terminés

**Branche** : `feature/avis` · **Fiche** : [fiche.md](fiche.md) · **Plan** : [plan.md](plan.md)

Revue du diff complet de la branche par rapport à `main`, avec la checklist de l'agent
relecteur (`.github/agents/relecteur.agent.md`). Cette revue a été faite par le même assistant
que l'implémentation, et non dans une conversation neuve comme le prévoit le TP : la refaire avec
l'agent relecteur, dans une conversation vierge, reste à faire.

## Défauts relevés

| Fichier | Problème | Décision |
|---|---|---|
| `backend/app/routers/reservations.py` (PATCH) | Le router choisissait entre annulation et clôture avec un `if` sur le statut : une règle métier (quelle transition est demandée) dans la couche HTTP. | **Corrigé** : `ReservationService.changer_statut` aiguille ; le router ne fait plus qu'appeler le service. |
| `backend/tests/test_avis.py` | Aucun test ne vérifiait les contraintes `UNIQUE` et `CHECK` de la table `avis` elles-mêmes : le test du doublon passait grâce au contrôle du service. Retirer le `UNIQUE` de la migration ne faisait échouer aucun test. | **Corrigé** : deux tests insèrent directement en base (doublon, note 0 et 6) et attendent l'erreur de la contrainte nommée. |
| `backend/app/services/avis.py` | Deux avis envoyés exactement en même temps passent tous les deux le contrôle du service ; le second est arrêté par la contrainte `UNIQUE`, mais l'API répond alors `500` au lieu de `409`. | **Écarté pour le MVP** : l'intégrité des données est garantie par la base ; le cas demande deux envois simultanés par le même emprunteur. À reprendre si un gestionnaire d'`IntegrityError` est ajouté au projet. |
| `backend/app/services/item.py` | `round()` arrondit au pair le plus proche (4.25 → 4.2). | **Écarté** : l'écart d'un dixième est sans conséquence pour l'affichage d'une note. |
| Périmètre | Quatre fichiers de tests hors du plan ont été modifiés : `test_items.py`, `test_autorisations.py` (la lecture d'un item renvoie maintenant `note_moyenne` et `nb_avis`), `test_reservations.py` (`terminee` est désormais un statut accepté en `PATCH`), `test_services.py` (nouveau constructeur de `ItemService`). | **Accepté** : conséquences directes du changement de contrat prévu par le plan ; les assertions restent des égalités strictes. |

## Checklist

- [x] **API** : la note est validée par `AvisCreate` (entier de 1 à 5, `extra="forbid"`) ; codes
  conformes au plan (201, 401, 403, 404, 409, 422), vérifiés par les tests.
- [x] **Tests** : un test `test_ac_*` par critère (15 critères) ; tests de mutation ci-dessous.
- [x] **Base** : `UNIQUE avis_reservation_id_unique`, `CHECK avis_note_bornee`, clé étrangère
  `avis_reservation_id_fk` en cascade, toutes nommées ; testées directement.
- [x] **Couches** : règles dans `AvisService` et `ReservationService.cloturer` ; le repository ne
  fait que `flush()` ; migration `10b2a865dd0e` réversible (aller-retour testé), qui ne fait que
  créer une table ; `alembic check` : aucun écart entre modèles et base.
- [x] **Sécurité** : création d'avis et clôture protégées (401 sans jeton) ; auteur et
  propriétaire tirés du jeton ; 403 pour un tiers, l'emprunteur qui veut clôturer, le prêteur qui
  veut noter.
- [x] **Périmètre** : voir la dernière ligne du tableau ci-dessus.

## Tests de mutation

Une règle cassée à la fois, `tests/test_avis.py` relancé, puis le code restauré :

| Mutation | Tests devenus rouges |
|---|---|
| Contrôle de l'emprunteur retiré de `AvisService.creer` | `test_ac_02_3` (prêteur, tiers) |
| Contrôle du doublon retiré du service | `test_ac_02_5` |
| Contrôle du propriétaire retiré de `cloturer` | `test_ac_01_3` (emprunteur, tiers) |
| `UNIQUE` retiré de la migration | `test_la_base_refuse_deux_avis_sur_la_meme_reservation` (avant correction : **aucun**) |

## Recette

- `grep -rn "test_ac_" backend/tests` retrouve un test pour chaque ligne du tableau de
  traçabilité du plan.
- `docker compose exec backend pytest` : **174 tests au vert**.
- Recette manuelle du plan jouée sur le site (deux sessions, Alice prêteuse et Bob emprunteur) :
  - Bob ne peut pas clôturer (« pas le droit »), ni noter avant la clôture.
  - Alice clôture le prêt, mais ne peut pas le noter.
  - L'avis de Bob s'affiche « 4.0 / 5 (1 avis) », y compris déconnecté.
  - Un second avis et une note de 9 sont refusés avec un message ; clôturer une réservation déjà
    terminée aussi.

## Seconde revue, en contexte vierge (18 décembre)

La revue ci-dessus a été faite dans la conversation où le code avait été écrit. La feature a été
relue une seconde fois après sa fusion, par un agent neuf : il n'avait que les consignes du
relecteur, `AGENTS.md`, la fiche, le plan et le diff de la branche, et ne connaissait pas la
revue précédente. Les corrections passent par une pull request dédiée.

| Défaut relevé | Gravité | Décision |
|---|---|---|
| **Un propriétaire peut noter son propre matériel** : il réserve son objet, clôture le prêt et se laisse 5/5, ce qui gonfle la note de l'annonce. La première revue ne l'avait pas vu. | À corriger | **Corrigé** : `AvisService.creer` refuse (409) ; test `test_le_proprietaire_ne_peut_pas_noter_son_propre_materiel`. |
| L'arrondi de la note d'une annonce n'était pas testé (4.5 et 3.0 sont exacts). | Mineur | **Corrigé** : notes 4, 4, 5 → 4.3. |
| AC-02.1 et AC-02.3 ne relisaient pas l'état après l'appel. | Mineur | **Corrigé** : relecture de la réputation de l'annonce (1 avis, ou 0 après un refus). |
| La note accepte `true` (lue comme 1) ou `4.0`. | Mineur | **Écarté** : le formulaire envoie la note en texte, qu'un type strict refuserait ; la valeur reste un entier de 1 à 5. |
| Deux avis simultanés : 500 au lieu de 409. | Mineur | **Écarté**, déjà relevé ci-dessus. |
| Le router `items` assemble l'annonce et sa réputation. | Mineur | **Écarté** : les services renvoient des modèles, pas des schémas ; aucune règle métier dans le router. |
| Les boutons « Clôturer » et « Laisser un avis » sont visibles de tous. | Mineur | **Écarté**, puis **corrigé** le 20 décembre (voir plus bas) : le backend refusait bien, mais la page proposait des actions impossibles. |
| Fichiers hors du plan non signalés (README, trois fichiers de tests, et les commits d'outillage du TP sur la même branche). | Mineur | **Reconnu** : les tests sont signalés plus haut, pas le README ni l'outillage. Les features suivantes ont eu chacune leur branche propre. |

Tests de mutation sur les ajouts : retirer le contrôle « propre matériel » ou l'arrondi fait
passer au rouge le test correspondant.

## Correction après la recette locale (20 décembre)

En rejouant tout le parcours dans le navigateur, la décision « Écarté » sur les boutons visibles
de tous s'est révélée mauvaise pour l'utilisateur : après avoir laissé son avis, Bob voyait
toujours le formulaire, et le renvoyer affichait un refus. Il voyait aussi « Clôturer » sur sa
propre réservation. Le backend refusait bien (403/409), mais la page proposait des actions
impossibles.

| Changement | Où |
|---|---|
| Chaque emprunt de `GET /auth/me/emprunts` porte `avis_laisse` (une requête pour toute la liste). | `EmpruntRead`, `AvisService.emprunts_deja_notes`, route `mes_emprunts` |
| La page d'un objet ne montre que les actions permises : « Annuler » à l'emprunteur et au propriétaire, « Clôturer » au propriétaire, le formulaire d'avis à l'emprunteur tant qu'il n'a pas donné son avis, puis « Avis laissé, merci. ». | `frontend/app/routers/items.py`, `items/detail.html` |
| Le backend reste seul juge : ses contrôles 403/409 sont inchangés. | — |

Deux tests ajoutés (212 au total) : `avis_laisse` passe à vrai après l'avis, et la note du prêteur
sur l'emprunteur ne compte pas comme un avis laissé. Mutations : forcer `avis_laisse` à faux, ou
compter la mauvaise cible, fait passer ces tests au rouge. Recette dans le navigateur avec Alice
et Bob.
