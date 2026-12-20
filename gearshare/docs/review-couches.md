# Review de la verticale `reservations` (TP4.2, étape 7.4)

Relue à froid après l'avoir écrite, fichier par fichier : `schemas/reservation.py`,
`repositories/reservation.py`, `services/reservation.py`, `routers/reservations.py`.

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | Le router ne fait que traduire : schéma en entrée, appel au service, objet renvoyé. |
| Aucune `HTTPException` dans le service (uniquement les exceptions métier) | OK | Le service ne lève que `RessourceIntrouvable` et `ConflitMetier`. Le 409 « déjà annulée », qui était une `HTTPException` dans le router du TP2, est maintenant un `ConflitMetier` du service. |
| Aucun `commit()` dans le repository | OK | `flush()` seulement. La frontière transactionnelle est `get_db` (un commit par requête). |
| `response_model` sur les 4 routes | OK | — |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` (`from_attributes=True`) : id, item_id, borrower_id, dates, statut. Pas de relation imbriquée, donc rien d'un utilisateur n'est exposé. |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | `date_debut < fin AND date_fin > debut`, limitée aux `active`. Vérifié par 9 cas paramétrés et 3 mutations (voir `cas-tests-chevauchement.md`). |
| Pas de f-string dans une requête SQL | OK | Les seules f-strings construisent des **valeurs** (`f"%{q}%"`) passées à `ilike`, qui les envoie en paramètre lié, jamais concaténées dans le SQL. |
| Pas de N+1 sur `GET /reservations` (si la relation `item` est chargée) | OK | `ReservationRead` ne lit aucune relation : une seule requête par page. Le N+1 était sur `GET /items` (`owner`), corrigé par `selectinload` (23 → 2 requêtes). |
| Migration relue, `downgrade()` testé | **KO puis corrigé** | La migration initiale générée laissait les clés étrangères et le `UNIQUE` sans nom. Ajout d'une `naming_convention` sur `Base`, puis régénération. Aller-retour `upgrade` / `downgrade base` / `upgrade` testé, et la suite de tests reconstruit la base de test par `downgrade base` + `upgrade head` à chaque lancement. |
| Aucune dépendance ajoutée sans justification | OK | SQLAlchemy, psycopg, Alembic et pydantic-settings sont demandés par le sujet. |

## Autres points relevés pendant la relecture

- **Méthode `list` dans les classes.** Une méthode nommée `list` masquait le type `list` dans les
  annotations des méthodes suivantes de la même classe (`-> list[Item]`), et faisait planter
  l'import : `TypeError: 'function' object is not subscriptable`. Renommée `lister` dans les
  repositories et les services.
- **Message de conflit.** « Réservation 3 déjà annulee » affichait la valeur brute du statut. Ajout
  d'un libellé (« déjà annulée », « déjà terminée »).
- **Notification injectée dans le service** (`notifier`) au lieu d'être remplacée par
  `monkeypatch` sur le module : les tests construisent le service avec un `Mock`, sans toucher au
  code.
- **Règle non reprise** : « on ne réserve pas son propre matériel » apparaît dans l'exemple du
  cours, mais pas dans les règles de l'étape 7.2. Elle n'est donc pas implémentée.
