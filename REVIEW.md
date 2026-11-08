# Review — ressource `reservations` (TP1, étape 6)

**Agent utilisé :** un assistant IA conversationnel (et non GitHub Copilot, comme le prévoyait le TP).
**Entrée donnée à l'agent :** `SPEC-reservations.md`, avec `app/routers/items.py` comme modèle de style.
**Code généré :** commit « TP1 (étape 6.2) ». **Corrections :** commit « TP1 (étape 6.3) : corrections de la review ».

| Point de contrôle | OK / KO | Vérification | Ce que j'ai corrigé |
|---|---|---|---|
| Les codes de statut correspondent à la spec (201, 404, 409) | **KO** (doc) | À l'exécution, c'est correct : `POST` → 201, `GET /reservations/999` → 404, 2ᵉ annulation → 409. Mais dans `/docs`, les routes n'annonçaient que 200 et 422 : le 404 et le 409 de la spec étaient invisibles pour un client. | Ajout de `responses={404: ...}` sur la lecture et `responses={404: ..., 409: ...}` sur l'annulation. |
| `response_model` présent sur les 4 routes | OK | Présent sur les 4 décorateurs de `app/routers/reservations.py`. | — |
| La validation `date_fin > date_debut` est bien dans le schéma Pydantic | OK | `model_validator(mode="after")` dans `ReservationCreate`. Dates égales ou inversées → 422, aucun `if` dans le router, et la règle apparaît dans le schéma OpenAPI. | — |
| Le router n'accède pas au stockage de `items` | OK | Aucun import de `app.routers.items` : `FAKE_DB` est propre à `reservations`. | — (mais voir la limite sur `item_id` plus bas) |
| Pas d'`async def` sans `await` | OK | Toutes les routes sont en `def`. | — |
| Aucune dépendance ajoutée dans `requirements.txt` (ou justifiée) | OK | `requirements.txt` inchangé. | — |
| Les routes littérales sont déclarées avant les routes paramétrées | OK | Pas de conflit possible : `/{reservation_id}/annuler` a un segment de plus que `/{reservation_id}`, et il n'y a pas de route littérale de même longueur. | — |
| Le code renvoie une réponse cohérente pour `POST /reservations/999/annuler` | OK | 404 « Réservation 999 introuvable » (le 404 est vérifié avant le 409, pas de 500). | — |

## Limites relevées (hors spec, à garder en tête)

- `item_id` n'est pas vérifié : on peut réserver l'item 999, qui n'existe pas (201). C'est une
  conséquence directe de la contrainte « aucun accès à FAKE_DB de items ». Cela se réglera avec
  la clé étrangère en séance 3.
- Aucun contrôle de chevauchement : deux réservations actives du même item sur les mêmes dates
  sont acceptées.
- La liste n'a pas de `skip`, contrairement à `GET /items` (non demandé par la spec).

## Point repéré aussi sur `items` (PATCH)

`exclude_unset=True` ne suffit pas : un `PATCH {"titre": null}` passait la validation et
écrivait `None` dans un champ obligatoire, ce qui faisait planter `ItemRead` (erreur 500). Un
`field_validator` dans `ItemUpdate` refuse désormais `null` sur `titre`, `tarif_jour` et
`disponible` (→ 422), tout en laissant `description: null` effacer la description.
