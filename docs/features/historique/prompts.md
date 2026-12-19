# Traces des prompts et itérations — Historique de mes prêts

- **Mon rôle :** j'ai choisi la feature, demandé et comparé les options, tranché chaque
  décision, relu et validé la fiche puis le plan, et supervisé toute l'implémentation.
  **Chaque fois que l'assistant écrivait du code ou un document, je le vérifiais manuellement
  avant le commit** : relecture du diff, résultat des tests, comportement dans l'application.
- **Rôle de l'assistant IA :** assistant de code. Il proposait et exécutait ; il ne décidait pas.
- **Statut des traces :** synthèse fidèle de mes demandes et des itérations, rédigée à partir
  de mes échanges avec l'assistant. Les prompts ne sont pas reproduits mot pour mot.

## 1. Choix de la feature

- **Ma demande :** des features utiles aux étudiants, réalisables dans le temps du projet, qui
  s'appuient sur le socle existant.
- **Itération :** l'assistant a listé des pistes ; **j'ai choisi « Historique de mes prêts »**,
  parce qu'un étudiant ne pouvait voir nulle part ce qu'il avait emprunté ni ce qu'on lui avait
  emprunté.

## 2. Décisions de conception

- **Ma demande :** les options possibles pour chaque point ouvert, et leurs conséquences, pour
  choisir le meilleur moyen de faire.

| Question | Options étudiées | Ma décision | Ma raison |
|---|---|---|---|
| Forme de l'API | Deux routes sous le compte, ou un paramètre `role` sur `/reservations` | Deux routes : `/auth/me/emprunts` et `/auth/me/prets` | L'identité vient du jeton ; impossible de demander l'historique d'un autre |
| Statuts affichés | Tous, ou seulement les prêts terminés | Tous | Un historique complet, annulations comprises |
| Volume | Les 50 plus récentes, ou tout avec pagination | Les 50 plus récentes | Suffisant pour un étudiant, et simple |
| Ce que voit le prêteur | Le nom affiché, ou le nom et l'email | Le nom affiché seulement | Ne pas exposer l'email des emprunteurs |

## 3. Fiche et plan

- **Ma demande :** rédiger la fiche avec mes décisions (2 user stories, 8 critères
  d'acceptation), puis un plan en 3 étapes, sans migration.
- **Ma vérification :** j'ai relu et validé la fiche, puis le plan, **avant toute ligne de code**.

## 4. Implémentation, étape par étape

Ma demande était la même à chaque étape : **implémenter uniquement cette étape du plan, avec
ses tests, et me montrer le résultat.** Je vérifiais ensuite moi-même avant de valider le commit.

| Étape | Ce que j'ai demandé | Ce que j'ai vérifié avant le commit |
|---|---|---|
| 1. Mes emprunts (API) | `GET /auth/me/emprunts`, les plus récents d'abord, limite à 50 | Relecture du repository et des tests ; suite verte |
| 2. Mes prêts (API) | `GET /auth/me/prets`, objet et emprunteur chargés sans N+1 | Suite verte ; nombre de requêtes compté : 4 avec `selectinload`, 10 sans |
| 3. Page « Mon historique » | Les deux listes dans le frontend, lien dans la barre de navigation | Recette dans le navigateur, avec et sans connexion |

## 5. Revues

- **Première revue :** j'ai demandé une relecture suivant la checklist du relecteur. J'ai
  gardé deux tests qui vont au-delà des critères (email non exposé, limite de 50), et écarté une
  remarque hors périmètre. Raisons dans [revue.md](revue.md).
- **Seconde revue, en contexte vierge :** j'ai voulu une relecture par un agent neuf, sans accès
  à nos échanges. Il a montré que quatre tests ne protégeaient pas leur règle : trier par date
  de création au lieu de la date de début, ou retirer le filtre par utilisateur dans les listes
  vides, ne faisait échouer aucun test.
- **Mes décisions :** corriger les tests (données créées dans l'ordre inverse des dates,
  réservations d'autres utilisateurs pendant les tests des listes vides).
- **Ma vérification :** avant la correction, le tri par création ne faisait échouer **aucun**
  test ; après, il en fait échouer 3. Chaque filtre retiré fait échouer 2 tests au lieu d'un.

## 6. Pull requests

- La feature est passée par la pull request #2, et la correction des tests par la pull
  request #5. J'ai fait publier les revues sur ces deux pull requests et validé chaque fusion.
