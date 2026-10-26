# Review — ressource `reservations` (séance 1, étape 6)

**Agent utilisé :** un assistant IA conversationnel (et non GitHub Copilot comme prévu par le TP).
**Entrée donnée à l'agent :** `SPEC-reservations.md` et `app/routers/items.py` comme modèle de style.

| Point de contrôle | OK / KO | Vérification | Ce que j'ai corrigé |
|---|---|---|---|
| Les codes de statut correspondent à la spec (201, 404, 409) | OK | `POST` → 201 ; `GET /reservations/999` → 404 ; 2ᵉ annulation → 409 | |
| `response_model` présent sur les 4 routes | OK | Présent sur les 4 décorateurs de `app/routers/reservations.py` | |
| La validation `date_fin > date_debut` est bien dans le schéma Pydantic | OK | `model_validator(mode="after")` dans `ReservationCreate` ; dates égales ou inversées → 422 (pas de `if` dans le router) | |
| Le router n'accède pas au stockage de `items` | OK | Aucun import de `app.routers.items` ; `FAKE_DB` propre à `reservations` | |
| Pas d'`async def` sans `await` | OK | Toutes les routes sont en `def` | |
| Aucune dépendance ajoutée dans `requirements.txt` (ou justifiée) | OK | `requirements.txt` inchangé | |
| Les routes littérales sont déclarées avant les routes paramétrées | OK | Pas de conflit possible ici : `/{reservation_id}/annuler` a un segment de plus que `/{reservation_id}` | |
| Le code renvoie une réponse cohérente pour `POST /reservations/999/annuler` | OK | 404 « Réservation 999 introuvable » (pas de 500 ni de 409) | |

## Limites relevées (pas dans la spec, mais à garder en tête)

- `item_id` n'est pas vérifié : on peut réserver l'item 999 qui n'existe pas. C'est une conséquence
  directe de la contrainte « aucun accès à FAKE_DB de items ». Cela se règlera avec la clé
  étrangère en séance 3.
- Aucun contrôle de chevauchement : deux réservations actives du même item sur les mêmes dates
  sont acceptées (traité en séance 4).
- La liste n'a pas de `skip`, contrairement à `GET /items` (non demandé par la spec).

## Point repéré aussi sur `items` (PATCH)

`exclude_unset=True` ne suffit pas : un `PATCH {"titre": null}` passait la validation et aurait
écrit `None` dans un champ obligatoire, ce qui fait planter `ItemRead` (erreur 500). Un
`field_validator` dans `ItemUpdate` refuse désormais `null` sur `titre`, `tarif_jour` et
`disponible` (→ 422), tout en laissant `description: null` effacer la description.
