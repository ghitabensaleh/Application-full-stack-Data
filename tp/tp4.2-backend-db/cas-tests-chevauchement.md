# Cas de chevauchement des réservations (TP4.2, étape 7.3)

## La condition

Créneau existant `[E_debut, E_fin)`, créneau demandé `[D_debut, D_fin)`.

Il est plus simple de raisonner sur l'absence de conflit : les deux créneaux **ne se chevauchent
pas** si l'un se termine avant que l'autre commence, c'est-à-dire si `E_fin <= D_debut` ou si
`D_fin <= E_debut`. En prenant la négation, il y a conflit si :

```text
E_debut < D_fin  ET  E_fin > D_debut
```

Ce sont deux comparaisons, écrites dans `ReservationRepository.find_chevauchements`, et limitées aux
réservations `active`.

**Décision sur les réservations jointives** : une réservation qui commence le jour où une autre se
termine **n'est pas** en conflit. `date_fin` est le jour où le matériel est rendu, et il peut
repartir le même jour. D'où les inégalités **strictes**.

## Les cas, rejoués sur l'API

Réservation existante (active) : item 2, du **2030-09-01 au 2030-09-05**. Chaque créneau demandé
est envoyé par `POST /reservations` (`curl`). Une demande acceptée est aussitôt annulée pour ne pas
gêner le cas suivant.

| Cas | Créneau demandé | Code attendu | Code obtenu |
|---|---|---|---|
| Avant | 2030-08-25 → 2030-08-30 | 201 | 201 |
| Après | 2030-09-07 → 2030-09-10 | 201 | 201 |
| Chevauchement partiel au début | 2030-08-28 → 2030-09-03 | 409 | 409 « Ce créneau est déjà réservé » |
| Chevauchement partiel à la fin | 2030-09-03 → 2030-09-08 | 409 | 409 |
| Englobant | 2030-08-28 → 2030-09-10 | 409 | 409 |
| Inclus | 2030-09-02 → 2030-09-04 | 409 | 409 |
| Identique | 2030-09-01 → 2030-09-05 | 409 | 409 |
| Jointif après (commence le jour de la fin) | 2030-09-05 → 2030-09-08 | 201 | 201 |
| Jointif avant (finit le jour du début) | 2030-08-28 → 2030-09-01 | 201 | 201 |
| Même créneau qu'une réservation **annulée** | 2030-08-28 → 2030-09-03, après annulation de l'existante | 201 | 201 |

Les autres règles du service, rejouées de la même façon :

| Cas | Code attendu | Code obtenu |
|---|---|---|
| Item inexistant (999) | 404 | 404 « Item 999 introuvable » |
| Emprunteur inexistant (999) | 404 | 404 « Utilisateur 999 introuvable » |
| Item indisponible | 409 | 409 « Ce matériel n'est pas disponible » |
| Annuler une réservation déjà annulée | 409 | 409 « Réservation 2 déjà annulée : impossible de l'annuler » |
| `PATCH` avec `{"statut": "active"}` | 422 | 422 |

## Automatisation

Ces cas sont automatisés dans `backend/tests/test_services.py` :
`test_detection_chevauchement`, paramétré sur les 9 premières lignes, sur la vraie base de test.

Tests de mutation faits sur la requête :

| Mutation | Détectée par |
|---|---|
| Ne tester que « le début demandé tombe dans un créneau existant » (`E_debut <= D_debut < E_fin`) | `partiel_debut` et `englobant` rouges : la réservation demandée est acceptée alors qu'elle chevauche. C'est exactement l'erreur que le sujet annonce comme la plus fréquente. |
| `E_fin > D_debut` remplacé par `>=` | `jointif_apres` rouge |
| Filtre `statut = 'active'` retiré | `test_une_reservation_annulee_ne_bloque_pas_le_creneau` rouge |
