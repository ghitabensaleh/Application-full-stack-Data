# Retour d'expérience sur l'agent

J'ai conduit ce projet seule, du TP1 aux features. L'IA m'a servi d'**assistant de code** : un
assistant conversationnel qui lit et modifie le dépôt et lance les commandes (Docker, tests).
Je décidais quoi faire, dans quel ordre et jusqu'où. Il exécutait, dans un cadre que j'avais
fixé par écrit, et rien n'entrait dans le dépôt sans avoir été vérifié. Tout ce qui est ici reste
sous ma responsabilité, y compris les lignes qu'il a écrites.

Ce n'est pas GitHub Copilot : les fichiers de `.github/` (skill `fiche-feature`, agents
planificateur et relecteur) sont au format demandé par le TP, et c'est le même assistant qui a
joué leur rôle, en lisant ces fichiers.

## 1. Mon travail

| Ce que j'ai fait | Exemple concret |
|---|---|
| **Choisir quoi construire** | La feature avis (imposée par le TP), puis l'historique de mes prêts, choisi parmi plusieurs propositions. |
| **Trancher les décisions produit** | Pour l'historique : deux routes sous le compte, tous les statuts, les 50 plus récentes, l'emprunteur montré par son seul nom affiché (pas d'email). Ces choix sont dans la fiche. |
| **Valider avant de coder** | La fiche, puis le plan, validés avant la première ligne de code de chaque feature. |
| **Fixer le périmètre** | « Ni plus ni moins que le sujet » : rien n'a été ajouté qui n'était pas demandé. |
| **Faire respecter la stack du cours** | J'ai repéré que la base était en PostgreSQL 16 alors que la stack commune impose la 17, et j'ai fait corriger. |
| **Organiser le dépôt** | Un commit par étape, préfixé par le TP ; un tag par TP ; une branche et une pull request par feature ; des pushes étalés séance par séance. |
| **Exiger la preuve que ça marche** | Tests, recette et reconstruction depuis une base vide demandés avant chaque push et chaque fusion. |

## 2. Le cadre donné à l'IA

L'assistant ne travaillait jamais « librement ». Il avait plusieurs garde-fous :

- **Des règles écrites.** [`AGENTS.md`](../AGENTS.md) fixe la stack, les couches (router → service →
  repository), les exceptions métier, `flush()` sans `commit()`, le nommage des tests, et les
  interdits : pas de secret, pas de migration modifiée, l'identité vient du jeton.
- **Une fiche validée** avec des critères d'acceptation, puis **un plan validé** découpé en
  étapes. L'assistant implémentait une étape à la fois, en citant le plan.
- **Une étape = un commit**, tests au vert avant de passer à la suivante.
- **Un test par critère d'acceptation** (`test_ac_<story>_<critère>_…`), pour vérifier que chaque
  ligne de la fiche est couverte.
- **Une revue avec checklist** (API, tests, base, couches, sécurité, périmètre). Chaque défaut
  est corrigé ou écarté avec une raison écrite dans `revue.md`.
- **Une pull request par feature**, fusionnée seulement après la recette.

## 3. Tout a été vérifié

| Vérification | Résultat |
|---|---|
| Suite de tests complète (`docker compose exec backend pytest`) | **184 tests au vert** sur `main`, après fusion des trois pull requests |
| Un test par critère d'acceptation | 23 critères (15 pour les avis, 8 pour l'historique), chacun retrouvé par `grep test_ac_` |
| Tests de mutation (une règle cassée à la fois) | Chaque règle cassée fait passer au moins un test au rouge |
| Migrations | Aller-retour `upgrade` / `downgrade` testé ; `alembic check` sans écart |
| N+1 | Requêtes comptées avec `SQL_ECHO` : 22 → 2 sur `GET /items`, 10 → 4 sur l'historique |
| Recette manuelle | Jouée dans le navigateur avec deux comptes (Alice prêteuse, Bob emprunteur) |
| Démarrage à froid | `docker compose down -v` puis `up --build` : base vide, migrations appliquées, API et site qui répondent, sur PostgreSQL 17 |

## 4. Les erreurs de l'IA, et le garde-fou qui les a arrêtées

L'assistant s'est trompé, comme prévu. Le cadre a servi à ça : aucune de ces erreurs n'est
restée dans le code livré. Le détail est dans les revues : [`REVIEW.md`](../REVIEW.md) (TP1),
[`review-couches.md`](review-couches.md) et [`review-migrations.md`](review-migrations.md)
(TP4.2), [`avis/revue.md`](features/avis/revue.md) et
[`historique/revue.md`](features/historique/revue.md).

| Où | Erreur de l'IA | Garde-fou qui l'a arrêtée | Correction |
|---|---|---|---|
| TP1, `reservations` | Les codes 404 et 409 étaient bien renvoyés, mais absents de `/docs`. | Relecture de `/docs` avec la checklist du TP, et non des seuls tests. | `responses={404: …, 409: …}` sur les routes. |
| TP1, `items` | `PATCH {"titre": null}` provoquait une erreur 500. | Essai d'un cas limite pendant la review. | `field_validator` qui refuse `null` (422). |
| TP4.2, migration | Clés étrangères et `UNIQUE` générés sans nom. | Relecture de la migration, ligne par ligne. | `naming_convention`, migration régénérée. |
| TP4.2, renommage | `--autogenerate` traduisait un renommage par suppression + ajout : risque de perdre tous les tarifs. | Migration appliquée sur une base avec des données avant d'être gardée. | Migration écrite à la main (`alter_column`). |
| TP4.2, couches | Une méthode `list` masquait le type `list` : `TypeError` à l'import. | Exécution systématique. | Méthodes renommées `lister`. |
| TP4.2, `GET /items` | N+1 : 22 requêtes pour 21 items. | Comptage des requêtes (`SQL_ECHO`). | `selectinload` : 2 requêtes. |
| TP4.2, `POST /items` | Propriétaire inexistant → erreur 500. | Essai volontaire avec `owner_id: 999`. | Contrôle dans le service : 404. |
| Avis | Un `if` métier dans le router, contraire à `AGENTS.md`. | Revue avec checklist. | Déplacé dans `ReservationService.changer_statut`. |
| Avis | Le `UNIQUE` de la table `avis` n'était protégé par aucun test. | Test de mutation. | Deux tests directement en base. |
| Avis | Une méthode `reputation` ajoutée en double. | Lecture du diff avant le commit. | Doublon supprimé. |
| Avis | Deux avis simultanés : 500 au lieu de 409. | Revue. | **Écarté avec une raison** : la base garantit l'intégrité. |
| Projet | Base en `postgres:16` alors que la stack impose la 17. | **Ma relecture de la stack du cours.** | Passage en 17 (PR #3). `tp-db/` reste en 16, comme le demande le TP3. |
| Projet | README incomplet (pages des avis et de l'historique). | Relecture finale du dépôt, avant le rendu. | README complété. |

## 5. Limites, en toute transparence

- **Pas de conversation neuve.** La fiche, le plan, le code et la revue ont été faits dans la
  même conversation, alors que le TP demande une conversation neuve pour la fiche, le plan et la
  revue. Pour répondre à la question de l'étape 6 du TP : un relecteur qui a vu le code s'écrire
  relit ce qu'il croit avoir écrit, avec les mêmes angles morts. J'ai compensé par la checklist
  et les tests de mutation, mais une revue dans une conversation vierge reste à faire.
- **Pas de reviews croisées.** Je travaille seule : les pull requests n'ont pas été relues par
  une autre personne.
- **Le N+1 de l'historique est vérifié à la main**, et non par un test.

## 6. Ce que je retiens

1. **Le cadre compte plus que l'outil.** Avec `AGENTS.md`, une fiche et un plan validés,
   l'assistant respectait les conventions dès le premier jet. Sans eux, il aurait décidé seul.
2. **Du code qui n'a pas tourné est une hypothèse.** La moitié des erreurs ne se voyaient qu'à
   l'exécution : l'import, la migration sur des données, le N+1, le 500.
3. **L'IA suit les règles écrites, sans vérifier d'où elles viennent.** Elle avait écrit elle-même
   « PostgreSQL 16 » dans `AGENTS.md` en recopiant le TP3, puis l'avait respecté. C'est ma
   relecture qui l'a corrigé : les instructions données à l'agent se relisent aussi.
