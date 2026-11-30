# Migrations, exceptions, N+1 et contrat de l'API (TP4.2)

## 1. Migration initiale : relecture

`alembic revision --autogenerate -m "schema initial"`, puis relecture complète du fichier.

| Point vérifié | Résultat |
|---|---|
| Ordre des tables (`users` avant `items`, avant `reservations`) | OK |
| Clés étrangères et `ondelete` | OK : `CASCADE` sur `items.owner_id` et `reservations.item_id`, rien sur `reservations.borrower_id` (décision du TP3) |
| Contraintes `CHECK` nommées | OK : `items_tarif_positif`, `dates_coherentes`, `statut_valide` |
| Index sur les clés étrangères | OK : `ix_items_owner_id`, `ix_reservations_item_id`, `ix_reservations_borrower_id` |
| `downgrade()` dans l'ordre inverse | OK |
| **Noms des clés étrangères et du `UNIQUE` sur l'email** | **KO** : aucun nom, PostgreSQL aurait choisi `items_owner_id_fkey`, `users_email_key`… |

Correction, sans toucher à la migration (comme le demande le sujet) : une `naming_convention` sur
la `MetaData` de `Base` (`app/models/base.py`), fichier supprimé, migration régénérée. Toutes les
contraintes sont maintenant nommées (`items_owner_id_fk`, `users_email_unique`…).

Aller-retour testé : `upgrade head` → `downgrade base` (il ne reste que `alembic_version`) →
`upgrade head`, sans erreur. `alembic check` confirme que les modèles et la base sont alignés
(« No new upgrade operations detected »).

## 2. Le piège du renommage (étape 3bis)

Deux items insérés en base, puis `tarif_jour` renommé en `prix_jour` dans le modèle `Item`.

**Migration générée par `--autogenerate` :**

```python
def upgrade() -> None:
    op.add_column('items', sa.Column('prix_jour', sa.Numeric(precision=8, scale=2), nullable=False))
    op.drop_column('items', 'tarif_jour')
```

Alembic ne voit pas un renommage : il voit une colonne supprimée et une colonne ajoutée.

**Prédiction :** la nouvelle colonne est `NOT NULL` sans valeur par défaut, et la table contient
déjà deux lignes, donc l'`ADD COLUMN` échoue. Si la colonne avait été nullable, la migration serait
passée en silence : `prix_jour` vide partout, puis `tarif_jour` supprimée, donc **tous les tarifs
perdus**. Autre défaut : le `CHECK` sur le tarif n'est pas recréé, car autogenerate ne détecte pas
les `CHECK`.

**Observé** en appliquant la migration générée telle quelle :

```text
sqlalchemy.exc.IntegrityError: (psycopg.errors.NotNullViolation)
column "prix_jour" of relation "items" contains null values
```

La migration est annulée en bloc (DDL transactionnel sous PostgreSQL) : `alembic_version` est
restée sur la révision précédente, et les deux tarifs (8.50 et 5.00) sont intacts.

**Correction à la main :**

```python
def upgrade() -> None:
    op.alter_column("items", "tarif_jour", new_column_name="prix_jour")


def downgrade() -> None:
    op.alter_column("items", "prix_jour", new_column_name="tarif_jour")
```

Appliquée : `SELECT id, titre, prix_jour FROM items` renvoie bien 8.50 et 5.00. Le `CHECK`
`items_tarif_positif` a suivi tout seul (`CHECK (prix_jour > 0)`), parce que PostgreSQL le relie à
la colonne et non à son nom. Puis `downgrade -1`, fichier supprimé, `tarif_jour` remis dans le
modèle : c'était un exercice.

## 3. Traduction des exceptions métier : gestionnaire global

Choix : **un gestionnaire global** (`@app.exception_handler(DomainError)` dans `app/main.py`, avec
la table `STATUS_PAR_EXCEPTION`), plutôt qu'un `try`/`except` dans chaque route. La correspondance
exception → code HTTP vit à un seul endroit, donc elle est cohérente dans toute l'API, et une
route ne peut pas l'oublier.

| Exception (`app/core/exceptions.py`) | Code |
|---|---|
| `RessourceIntrouvable` | 404 |
| `ConflitMetier` | 409 |
| `AccesRefuse` | 403 (séance 5) |

## 4. Point de contrôle de l'étape 1 : une erreur après un ajout

`get_db` valide la session à la fin de la requête, et l'annule (`rollback`) si une exception
remonte. Un objet ajouté puis suivi d'une erreur n'est donc **jamais** écrit en base.

Vérifié avec `POST /items` et `owner_id: 999` (utilisateur inexistant), dans deux versions du code :

| Version | Réponse | En base |
|---|---|---|
| Sans contrôle dans le service | **500** `Internal Server Error` (`ForeignKeyViolation` sur `items_owner_id_fk` dans les logs) | rien |
| **Version rendue** : le service vérifie que le propriétaire existe | **404** « Utilisateur 999 introuvable » | rien |

La 500 n'était pas le bon code : c'est au **service** de détecter ce cas, car il connaît la règle
et peut donner un message utile.

## 5. N+1 sur `GET /items` (étape 5)

`ItemRead` contient maintenant `owner` (`OwnerRead` : `id` et `display_name` seulement, ni email ni
`password_hash`). 20 utilisateurs et 20 items de plus insérés avec `generate_series`, puis
`SQL_ECHO=true` et `GET /items?limit=50` (21 items, 21 propriétaires différents) :

| | Requêtes `SELECT` |
|---|---|
| Avant (`select(Item)`) | **22** |
| Après (`select(Item).options(selectinload(Item.owner))`) | **2** |

D'où venait le N+1 : aucune boucle dans notre code. C'est la **sérialisation** par
`response_model=list[ItemRead]` qui lit `item.owner` sur chaque objet. Chaque accès déclenche un
chargement paresseux (une requête par propriétaire différent : 1 + 21 = 22). Avec `selectinload`,
SQLAlchemy charge tous les propriétaires de la page en une seule requête
`SELECT … FROM users WHERE users.id IN (…)`. `SQL_ECHO` est remis à `false`.

## 6. Modifications imposées au frontend par les changements de contrat

| Changement de contrat du backend | Effet observé | Modification dans `frontend/` |
|---|---|---|
| `POST /items` exige `owner_id` | Création refusée en 422 (« owner_id : Field required »), affichée proprement par le formulaire du TP4.1 | `owner_id` fixé sur l'utilisateur de démonstration (`DEMO_USER_ID = 1`, `# TODO séance 5`) dans `routers/items.py` ; l'utilisateur est inséré en base avec `psql` |
| `POST /reservations` exige `borrower_id` | Même chose pour la réservation | `ApiClient.create_reservation` prend un `borrower_id` ; la route passe `DEMO_USER_ID` |
| `ItemRead` contient `owner` | — | Aucune : le champ est ignoré par les templates |
| `tarif_jour` devient un `Decimal`, sérialisé en chaîne (`"8.50"` au lieu de `8.5`) | Affichage plus juste (« 8.50 € ») | Aucune |
| `POST /reservations` peut renvoyer 409 (créneau pris, item indisponible) | Sans changement, une réservation en conflit aurait affiché la page d'erreur | `409` ajouté aux erreurs affichées sur le formulaire de réservation (étape 7.5) |
| Annulation par `PATCH /reservations/{id}` | — | Aucune : déjà le contrat utilisé au TP4.1 ; l'ancienne route `POST …/annuler` est retirée du backend |

