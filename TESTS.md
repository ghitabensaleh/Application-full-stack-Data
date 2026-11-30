# Tests de l'API (TP2)

## Lancer les tests

Dans le conteneur (rien à installer en local) :

```bash
docker compose run --rm backend pytest
docker compose run --rm backend pytest --cov=app --cov-report=term-missing
```

## Organisation

| Fichier | Contenu |
|---|---|
| `tests/conftest.py` | Fixtures : `storage` (remise à zéro des dictionnaires), `client` (dépend de `storage`), `item_velo`, `reservation_active` |
| `tests/test_health.py` | `GET /health` |
| `tests/test_items.py` | Contrat HTTP du CRUD `items` |
| `tests/test_reservations.py` | Contrat HTTP de `reservations`, notification d'annulation mockée |
| `tests/test_schemas.py` | Schémas Pydantic testés sans HTTP |

Chaque test part d'une API vide : `client` dépend de `storage`, qui vide les dictionnaires avant et
après le test. Pour que vider les dictionnaires suffise, les compteurs globaux `_next_id` ont été
supprimés : l'identifiant suivant se calcule à partir du stockage (`max(FAKE_DB, default=0) + 1`).

## Cas couverts

| Catégorie | Items | Réservations |
|---|---|---|
| Cas nominal | création 201 et relecture, liste, PUT, PATCH, DELETE 204 | création 201 statut `active` et relecture, annulation 200 |
| Validation (422) | titre trop court/long/manquant, tarif nul/négatif/manquant, champ inconnu, description trop longue, id `abc`/`0`/`-1`, `limit` 0/101, `skip` -1, `disponible=peut-etre`, PUT incomplet, PATCH `null` sur un champ obligatoire | dates égales ou inversées, `item_id` 0, date mal formée, champ manquant ou inconnu, `limit`/`item_id` invalides |
| Ressource absente (404) | GET, PUT, PATCH, DELETE sur `/items/999` | GET et annulation de `/reservations/999` |
| Conflit métier (409) | — | double annulation (et le statut reste `annulee`) |
| Effet de bord | DELETE puis GET → 404 ; PATCH persisté | statut persisté après annulation ; notification envoyée une seule fois |
| Cas limites | PATCH d'un seul champ ; `description: null` autorisé ; `skip`/`limit` ; `limit` par défaut à 20 | notification qui échoue |

Chaque `raise HTTPException` des routers a son test.

## Mock : notification à l'annulation

`envoyer_notification_annulation()` simule un effet de bord externe (un futur e-mail). Dans les
tests, elle est remplacée par un `Mock` (avec `monkeypatch`) :

- `assert_called_once_with(reservation_id=...)` : appelée avec le bon argument ;
- une double annulation (409) ne l'appelle pas une deuxième fois ;
- `side_effect=ConnectionError(...)` : **l'annulation reste acquise même si la notification
  échoue**. C'est une décision : l'erreur est journalisée, pas renvoyée au client.

## Couverture

```text
Name                          Stmts   Miss  Cover
-------------------------------------------------
app/main.py                       8      0   100%
app/routers/items.py             43      0   100%
app/routers/reservations.py      43      0   100%
app/schemas/item.py              25      0   100%
app/schemas/reservation.py       19      0   100%
-------------------------------------------------
TOTAL                           138      0   100%
```

64 tests au TP2 (70 depuis le TP4.1, avec la route `PATCH`). 100 % ne prouve pas que les tests vérifient quelque chose, seulement que chaque ligne
est exécutée : d'où les tests de mutation ci-dessous.

## Tests de mutation (code cassé volontairement)

Une règle cassée à la fois, la suite relancée, puis le code d'origine remis :

| Mutation | Résultat | Tests devenus rouges |
|---|---|---|
| Le 409 de double annulation est désactivé (`if False:`) | 2 échecs | double annulation → 409 ; une seule notification |
| `date_fin <= date_debut` remplacé par `<` dans le schéma | 1 échec | dates égales → 422 |
| `exclude_unset=True` retiré du PATCH | 3 échecs | PATCH d'un seul champ ; PATCH persisté ; `description: null` |
| `extra="forbid"` retiré de `ItemCreate` | 2 échecs | champ inconnu → 422 (HTTP et schéma) |
| `try/except` autour de la notification retiré | 1 échec | annulation réussie malgré l'échec de la notification |

Aucune mutation n'est passée inaperçue.

## Limite connue

`max(FAKE_DB) + 1` réutilise l'identifiant d'un item supprimé s'il était le dernier. C'est
acceptable pour un stockage en mémoire : PostgreSQL attribuera les identifiants plus tard.

## Depuis le TP4.2 : la même suite, sur PostgreSQL

Les dictionnaires en mémoire ont été remplacés par PostgreSQL. La forme des tests ne change pas
(`TestClient`, Given/When/Then, `parametrize`, fixtures dans `conftest.py`) ; seule la préparation
de l'état évolue :

| Séance 2 | TP4.2 |
|---|---|
| `Storage` + `reset_all()` sur les dictionnaires | fixture `db` : une session dans une transaction **annulée** à la fin de chaque test |
| `client` dépend de `storage` | `client` dépend de `db`, injectée par `app.dependency_overrides[get_db]` |
| `storage.items[i] = {...}` pour un Given volumineux | `db.add_all([...])` + `flush()` |
| `monkeypatch` sur la notification | notification **injectée** dans `ReservationService` |

La base de test (`gearshare_test`) est construite par `alembic downgrade base` puis
`upgrade head` au début de la session pytest : les migrations sont donc testées à chaque lancement.

Les règles métier des réservations sont testées **dans le service, sans HTTP**
(`tests/test_services.py`), dont les 9 cas de chevauchement paramétrés ; le contrat HTTP de chaque
route reste testé une fois dans `test_items.py` et `test_reservations.py`.

Résultat : 90 tests, 98 % de couverture. Les seules lignes non couvertes sont celles de `get_db`,
remplacée dans les tests par construction.

## Depuis le TP5 : authentification et autorisations

- `client_alice`, `client_bob`, `client_chloe` : **trois instances distinctes** de `TestClient`,
  chacune avec son en-tête `Authorization`. Le jeton est fabriqué directement par
  `create_access_token` : le login a ses propres tests, les autres n'ont pas à le rejouer.
  `client` reste anonyme.
- `tests/test_autorisations.py` : chaque ligne de la matrice d'autorisation testée trois fois
  (anonyme → 401, propriétaire → succès, autre utilisateur → 403).
- `tests/test_auth.py` : inscription (201, 409, 422), login (le même 401 et le même corps pour
  un mauvais mot de passe et pour un email inexistant), payload limité à `sub`/`iat`/`exp`,
  `/auth/me`, six jetons invalides qui donnent le même 401, utilisateur supprimé.
- `tests/test_security.py` : hachage sans base ni HTTP (sel aléatoire, condensat malformé, autre
  coût, temps de calcul).
- `tests/test_services.py` : la propriété vérifiée **dans les services** (`AccesRefuse`), sans
  HTTP.

Expérience imposée : retirer `CurrentUser` de `DELETE /items/{id}` fait échouer 2 tests, ceux
de la matrice (anonyme → 401, autre utilisateur → 403), et aucun test nominal.

Résultat : 147 tests, 98 % de couverture (seules les lignes de `get_db`, remplacée dans les
tests, ne sont pas exécutées).
