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
| **Choisir quoi construire** | La feature avis (imposée par le TP), puis deux features à moi : l'historique de mes prêts, et la note du prêteur sur l'emprunteur. |
| **Trancher les décisions produit** | Pour l'historique : deux routes sous le compte, tous les statuts, les 50 plus récentes, l'emprunteur montré par son seul nom affiché (pas d'email). Ces choix sont dans la fiche. |
| **Valider avant de coder** | La fiche, puis le plan, validés avant la première ligne de code de chaque feature. |
| **Fixer le périmètre** | « Ni plus ni moins que le sujet » : rien n'a été ajouté qui n'était pas demandé. |
| **Faire respecter la stack du cours** | J'ai repéré que la base était en PostgreSQL 16 alors que la stack commune impose la 17, et j'ai fait corriger. |
| **Organiser le dépôt** | Un commit par étape, préfixé par le TP ; un tag par TP ; une branche et une pull request par feature ; des pushes étalés séance par séance. |
| **Rendre le projet facile à essayer** | Après une recette complète en local, du point de vue de chaque compte : données de démonstration en une commande, page d'accueil, parcours guidé dans le README, dates et statuts en français. Aucune règle métier ajoutée. |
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
- **Ma vérification manuelle avant chaque commit** : relecture du diff, résultat des tests,
  comportement dans l'application, y compris quand je vérifiais de mon côté sans le signaler.
- **Des traces de mes demandes et des itérations**, feature par feature :
  [avis](features/avis/prompts.md), [historique](features/historique/prompts.md),
  [note de l'emprunteur](features/note-emprunteur/prompts.md). Ce sont des synthèses fidèles,
  pas des copies mot pour mot.

## 3. Tout a été vérifié

| Vérification | Résultat |
|---|---|
| Suite de tests complète (`docker compose exec backend pytest`) | **215 tests au vert**, avec les trois features |
| Un test par critère d'acceptation | 36 critères (15 pour les avis, 8 pour l'historique, 13 pour la note de l'emprunteur), chacun retrouvé par `grep test_ac_` |
| Tests de mutation (une règle cassée à la fois) | Chaque règle cassée fait passer au moins un test au rouge |
| Migrations | Aller-retour `upgrade` / `downgrade` testé ; `alembic check` sans écart |
| N+1 | Requêtes comptées avec `SQL_ECHO` : 22 → 2 sur `GET /items`, 10 → 4 sur l'historique |
| Recette manuelle | Jouée dans le navigateur avec deux comptes (Alice prêteuse, Bob emprunteur) |
| Données de démonstration | `python -m app.demo` sur une base vide : trois comptes, cinq objets, des prêts à chaque étape ; relancée, ne crée rien en double (3 tests) |
| Démarrage à froid | `docker compose down -v` puis `up --build` : base vide, migrations appliquées, API et site qui répondent, sur PostgreSQL 17 |

## 4. Les erreurs de l'IA, et le garde-fou qui les a arrêtées

L'assistant s'est trompé, comme prévu. Le cadre a servi à ça : aucune de ces erreurs n'est
restée dans le code livré. Le détail est dans les revues : [`REVIEW.md`](../../tp/tp1-api/REVIEW.md) (TP1),
[`review-couches.md`](../../tp/tp4.2-backend-db/review-couches.md) et [`review-migrations.md`](../../tp/tp4.2-backend-db/review-migrations.md)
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
| Projet | Base en `postgres:16` alors que la stack impose la 17. | **Ma relecture de la stack du cours.** | Passage en 17 (PR #3). `tp/tp3-db/` reste en 16, comme le demande le TP3. |
| Projet | README incomplet (pages des avis et de l'historique). | Relecture finale du dépôt, avant le rendu. | README complété. |
| Note de l'emprunteur | Un propriétaire pouvait se noter lui-même comme emprunteur (en réservant son propre objet) et gonfler sa réputation. Les 13 tests des critères étaient au vert. | **Revue en contexte vierge** par l'agent relecteur. | Refus dans le service, avec un test ; vérifié par mutation. |
| Avis | Le même trou existait pour l'avis sur un objet : un propriétaire pouvait noter son propre matériel. | **Seconde revue des avis, en contexte vierge.** | Refus dans le service, avec un test (PR dédiée). |
| Historique | Quatre tests restaient verts quand on cassait leur règle : trier par création au lieu de la date, ou retirer le filtre par utilisateur dans les listes vides. Ma première revue et ses mutations ne l'avaient pas vu. | **Seconde revue de l'historique, en contexte vierge.** | Données de test réordonnées et complétées ; chaque mutation fait maintenant échouer un test. |
| Avis, frontend | Le formulaire d'avis restait affiché après l'avis, et « Clôturer » était proposé à l'emprunteur. La revue l'avait vu mais écarté, car le backend refusait. | **Ma recette complète en local**, du point de vue de chaque utilisateur. | La page n'affiche que les actions permises ; champ `avis_laisse` testé et vérifié par mutation. |
| Revue | En rejouant les tests de mutation, mon script restaurait les fichiers depuis Git : une correction pas encore commitée a été effacée sans bruit. | Un test de mutation qui échouait pour une mauvaise raison, puis `git status`. | Correction réappliquée ; règle : toujours commiter avant de muter. |

## 5. Limites, en toute transparence

- **Des revues en contexte vierge, mais tardives pour deux features.** Les avis et l'historique
  ont d'abord été relus dans la conversation où le code avait été écrit, puis une seconde fois,
  après leur fusion, par un agent neuf. Pour répondre à la question de l'étape 6 du TP : un
  relecteur qui a vu le code s'écrire relit ce qu'il croit avoir écrit, avec les mêmes angles
  morts. Les trois revues en contexte vierge l'ont confirmé : elles ont trouvé deux trous
  d'auto-notation et quatre tests qui ne protégeaient rien, que les premières revues avaient
  laissés passer. Les fiches et les plans, eux, ont été écrits dans la conversation principale.
- **Des pull requests sans approbation.** GitHub interdit d'approuver sa propre pull request, et
  je travaille seule : les revues sont publiées en commentaire sur chaque pull request. Pour les
  trois premières, ces commentaires sont postérieurs à la fusion.
- **Un commit direct sur `main`.** Le premier commit du retour d'expérience n'est pas passé par
  une pull request. Je ne l'ai pas retiré, car il faudrait réécrire l'historique de `main` ; tout
  ce qui a suivi est passé par une pull request.
- **Le N+1 de l'historique est vérifié à la main**, et non par un test.
- **Des commits groupés.** J'ai beaucoup travaillé en local. Je développais et vérifiais chaque
  étape, puis je commitais mon avancée en la découpant en un commit par étape du plan, pour que
  l'historique reste lisible. C'est pour ça que plusieurs commits ont parfois la même heure.

## 6. Ce que je retiens

1. **Le cadre compte plus que l'outil.** Avec `AGENTS.md`, une fiche et un plan validés,
   l'assistant respectait les conventions dès le premier jet. Sans eux, il aurait décidé seul.
2. **Du code qui n'a pas tourné est une hypothèse.** La moitié des erreurs ne se voyaient qu'à
   l'exécution : l'import, la migration sur des données, le N+1, le 500.
3. **L'IA suit les règles écrites, sans vérifier d'où elles viennent.** Elle avait écrit elle-même
   « PostgreSQL 16 » dans `AGENTS.md` en recopiant le TP3, puis l'avait respecté. C'est ma
   relecture qui l'a corrigé : les instructions données à l'agent se relisent aussi.
