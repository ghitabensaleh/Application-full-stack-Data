# Revue — Le prêteur note l'emprunteur

**Branche** : `feature/note-emprunteur` · **Fiche** : [fiche.md](fiche.md) · **Plan** : [plan.md](plan.md)

Contrairement aux deux features précédentes, cette revue a été faite **dans un contexte vierge**,
comme le demande le TP. Un agent neuf, qui n'avait vu ni la conversation ni l'écriture du code, a
reçu les seules consignes de l'agent relecteur (`.github/agents/relecteur.agent.md`), avec
`AGENTS.md`, la fiche, le plan et le diff de la branche. Il n'a modifié aucun fichier. J'ai
ensuite décidé, défaut par défaut, de corriger ou d'écarter.

## Défauts relevés par le relecteur

| Fichier | Problème | Gravité | Décision |
|---|---|---|---|
| `backend/app/services/avis.py` | **Un propriétaire peut se noter lui-même** : rien n'empêche de réserver son propre objet. Alice réserve son vélo, clôture le prêt et se donne 5 : sa réputation d'emprunteur, montrée aux autres prêteurs, est truquée. | À corriger | **Corrigé** : `noter_emprunteur` refuse (409, « Vous ne pouvez pas vous noter vous-même ») ; test `test_le_proprietaire_ne_peut_pas_se_noter_lui_meme`. Interdire de réserver son propre objet serait la correction de fond, mais elle touche `ReservationService.creer`, hors du plan : à traiter dans une feature dédiée. |
| `backend/tests/test_note_emprunteur.py` | L'arrondi à une décimale n'était pas testé : la moyenne du test (2.5) est déjà exacte. | Mineur | **Corrigé** : notes 4, 4 et 5 → 4.3 (`test_la_reputation_est_arrondie_a_une_decimale`). |
| `backend/tests/test_note_emprunteur.py` | Aucun test ne vérifiait que l'emprunteur ne voit pas sa réputation dans ses emprunts. | Mineur | **Corrigé** : `test_l_emprunteur_ne_voit_pas_sa_reputation_dans_ses_emprunts`. |
| `backend/app/routers/auth.py` | `mes_prets` assemble lui-même prêts et réputations : `AGENTS.md` veut des routers « HTTP seulement ». | Mineur | **Écarté** : c'est ce que le plan prévoyait, et c'est le motif déjà en place pour la réputation d'un objet (`routers/items.py`). Les services renvoient des modèles, pas des schémas ; l'assemblage d'une réponse reste donc dans le router. Aucune règle métier n'y est. |
| `backend/tests/test_note_emprunteur.py` | Le N+1 n'est garanti par aucun test. | Mineur | **Écarté**, comme pour l'historique : un test qui compte les requêtes dépend des détails de SQLAlchemy. Vérifié à la main (voir plus bas). |
| `backend/app/services/avis.py` | Deux notes envoyées exactement en même temps : la contrainte `UNIQUE` garde les données, mais l'API répond 500 au lieu de 409. | Mineur | **Écarté**, comme pour les avis : l'intégrité est garantie par la base, et le cas demande deux envois simultanés par le même prêteur. À reprendre si un gestionnaire d'`IntegrityError` est ajouté au projet. |

## Remarque de la recette

Une note hors bornes est bien refusée, mais le message affiché est le texte brut de Pydantic
(« Input should be less than or equal to 5 »). C'est le même comportement que pour l'avis sur un
objet : la traduction des messages de validation concerne tout le frontend, pas cette feature.

## Checklist (relecteur, puis contrôlée)

- [x] **API** : `AvisCreate` (`extra="forbid"`, note entière de 1 à 5) ; `Path(ge=1)` ; codes
  201, 401, 403, 404, 409, 422 conformes au plan ; contrôles dans l'ordre 404 → 403 → 409.
- [x] **Tests** : un test `test_ac_*` par critère (13 critères), plus trois tests ajoutés après
  la revue ; tests de mutation ci-dessous.
- [x] **Base** : `CHECK avis_cible_valide`, `UNIQUE avis_reservation_cible_unique`, nommés ; la clé
  étrangère reste indexée (l'index composite commence par `reservation_id`) ; trois tests
  directement en base.
- [x] **Couches** : règles dans `AvisService.noter_emprunteur` ; `flush()` seulement ; migration
  `bbc304c3cd97` écrite à la main et réversible ; `alembic check` : aucun écart.
- [x] **Sécurité** : route protégée (401) ; auteur tiré du jeton ; 403 pour l'emprunteur et un
  tiers ; 409 pour se noter soi-même ; l'emprunteur n'est montré que par son nom affiché.
- [x] **Périmètre** : fichiers prévus par le plan, plus le README (route, page, tableau des
  features).

## Migration : aller-retour sur des données

Base contenant un avis sur l'objet (4) et une note d'emprunteur (2) sur la même réservation :

| Étape | Résultat |
|---|---|
| `downgrade -1` | L'avis sur l'objet (4) est gardé, la note d'emprunteur supprimée (annoncé par le plan), colonne `cible` retirée |
| `upgrade head` | L'avis redevient `objet:4` ; plus de valeur par défaut sur `cible` ; les cinq contraintes nommées présentes |

## Tests de mutation

Une règle cassée à la fois, tests de la feature relancés, puis le code restauré :

| Mutation | Tests devenus rouges |
|---|---|
| Contrôle du propriétaire retiré | `test_ac_01_3` |
| Contrôle « se noter soi-même » retiré | `test_le_proprietaire_ne_peut_pas_se_noter_lui_meme` |
| Contrôle du statut retiré | `test_ac_01_4` |
| Contrôle du doublon retiré (seule la base arrête le second envoi) | `test_ac_01_5` |
| Filtre `cible` retiré de la note d'un objet | `test_ac_02_4` |
| Filtre `cible` retiré de la réputation d'emprunteur | `test_ac_02_2` |
| Arrondi retiré | `test_la_reputation_est_arrondie_a_une_decimale` |

## N+1

`GET /auth/me/prets`, requêtes `SELECT` comptées :

| Nombre de prêts | Requêtes |
|---|---|
| 2 | 5 |
| 8 | 5 |

## Recette

- `docker compose exec backend pytest` : **208 tests au vert**.
- Recette manuelle du plan jouée sur le site (Alice prêteuse, Bob emprunteur) :
  - Alice voit « Bob — Pas encore de note » et le formulaire sur le prêt terminé.
  - Une note de 9 est refusée avec un message ; une note de 4 est acceptée, le prêt passe à
    « Noté » et Bob affiche « 4.0 / 5 (1 note) ».
  - Bob laisse un avis de 5 sur le vélo : la note du vélo est 5.0 (1 avis), sans la note de Bob
    comme emprunteur.
  - Bob ne voit aucune note sur lui dans ses emprunts.
