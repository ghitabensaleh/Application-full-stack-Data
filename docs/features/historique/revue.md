# Revue — Historique de mes prêts

**Branche** : `feature/historique` · **Fiche** : [fiche.md](fiche.md) · **Plan** : [plan.md](plan.md)

Revue du diff complet de la branche par rapport à `main`, avec la checklist de l'agent
relecteur. Comme pour la feature avis, cette revue a été faite par le même assistant que
l'implémentation, et non dans une conversation neuve : la refaire avec l'agent relecteur, dans
une conversation vierge, reste à faire.

## Défauts relevés

| Fichier | Problème | Décision |
|---|---|---|
| `backend/tests/test_historique.py` | Les tests ne vérifiaient pas l'absence de N+1, alors que le plan l'exige. | **Vérifié à la main** (voir plus bas) plutôt que par un test : compter les requêtes dans un test le lierait à des détails d'implémentation de SQLAlchemy. |
| Liste générale des réservations | `GET /reservations` montre toujours toutes les réservations à tout utilisateur connecté. | **Écarté** : hors périmètre de la fiche (section 5), à traiter dans une feature dédiée. |
| `backend/tests/test_historique.py` | Deux tests vont au-delà des critères : l'email de l'emprunteur n'est pas exposé, et la limite de 50 lignes. | **Gardés** : ils protègent deux décisions de la fiche (nom affiché seulement, 50 plus récentes). |

## Checklist

- [x] **API** : deux lectures sans paramètre de filtre (rien à valider) ; 200 et 401 conformes au
  plan.
- [x] **Tests** : un test `test_ac_*` par critère (8 critères), plus deux tests des décisions ;
  tests de mutation ci-dessous.
- [x] **Base** : aucune modification de schéma, donc aucune migration.
- [x] **Couches** : requêtes dans le repository (`lister_emprunts`, `lister_prets`), le service
  fixe la taille de l'historique, le router ne fait que traduire.
- [x] **Sécurité** : les deux routes exigent un jeton (401 sinon) ; l'utilisateur vient du jeton,
  aucun paramètre ne permet de lire l'historique d'un autre ; l'emprunteur n'est montré que par
  son nom affiché.
- [x] **Périmètre** : seuls les fichiers prévus par le plan ont été modifiés, plus le README
  (deux lignes dans le tableau des routes).

## Tests de mutation

| Mutation | Tests devenus rouges |
|---|---|
| Filtre sur l'emprunteur retiré de `lister_emprunts` | `test_ac_01_2` |
| Filtre sur le propriétaire retiré de `lister_prets` | `test_ac_02_2` |
| Ordre inversé (les plus anciennes d'abord) | `test_ac_01_1`, `test_l_historique_est_limite_aux_50_plus_recents` |

## N+1

`SQL_ECHO=true`, puis `GET /auth/me/prets` pour Alice (7 réservations, 6 emprunteurs
différents) :

| | Requêtes `SELECT` |
|---|---|
| Avec `selectinload` (code livré) | **4** |
| Sans `selectinload` | **10** |

## Recette

- `docker compose exec backend pytest` : **157 tests au vert**.
- Recette manuelle du plan jouée sur le site (Alice et Bob) :
  - Bob voit ses deux emprunts, le plus récent en premier, dont celui qu'il a annulé, et
    « Personne n'a encore emprunté votre matériel ».
  - Alice voit « Vous n'avez aucun emprunt » et ses deux prêts, avec le nom « Bob ».
  - Le lien « Mon historique » n'apparaît que connecté ; déconnecté, `/historique` renvoie à la
    connexion, puis revient sur l'historique.
