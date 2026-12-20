# Traces des prompts et itérations — Avis sur les prêts terminés

- **Mon rôle :** la feature est celle de la séance 6. J'ai préparé l'outillage de l'agent
  (`AGENTS.md`, skill `fiche-feature`, agents `planificateur` et `relecteur`), demandé et comparé
  les options, tranché chaque décision, relu et validé la fiche puis le plan, et supervisé toute
  l'implémentation. **Chaque fois que l'assistant écrivait du code ou un document, je le
  vérifiais manuellement avant le commit** : relecture du diff, résultat des tests, comportement
  dans l'application.
- **Rôle de l'assistant IA :** assistant de code. Il proposait et exécutait ; il ne décidait pas.
- **Statut des traces :** synthèse fidèle de mes demandes et des itérations, rédigée à partir
  de mes échanges avec l'assistant. Les prompts ne sont pas reproduits mot pour mot.

## 1. Outillage de l'agent

- **Ma demande :** suivre les étapes 0 à 2 du TP de la séance 6 : écrire les conventions du
  projet dans `AGENTS.md`, puis la skill et les deux agents, le relecteur en lecture seule.
- **Ma vérification :** j'ai relu chaque fichier pour qu'il corresponde au projet réel (stack,
  couches, commandes, interdits) avant le commit.

## 2. Décisions de conception

- **Ma demande :** les options possibles pour chaque point ouvert de la fiche, et leurs
  conséquences, pour choisir le meilleur moyen de faire.

| Question | Options étudiées | Ma décision | Ma raison |
|---|---|---|---|
| Quand un prêt est-il terminé ? | Clôture par le prêteur, ou automatique à la date de fin | Clôture par le prêteur | On ne note qu'un prêt réellement rendu |
| Qui laisse un avis ? | L'emprunteur seul, ou les deux | L'emprunteur | C'est la réputation du matériel qui manque |
| Combien d'avis par prêt ? | Un seul, ou plusieurs | Un seul, garanti par la base | Impossible de gonfler une moyenne |
| Avis modifiable ? | Oui ou non | Non | Moins de cas à gérer, pas de pression pour changer une note |
| Contenu | Note 1–5 + commentaire optionnel, ou commentaire obligatoire | Note + commentaire optionnel | Laisser un avis doit rester rapide |
| Réputation | Calculée à la lecture, ou stockée | Calculée à la lecture | Aucune donnée dupliquée à resynchroniser |

## 3. Fiche et plan

- **Ma demande :** la fiche avec la skill `fiche-feature` (3 user stories, dont la clôture,
  prérequis absent du socle), puis le plan avec l'agent `planificateur` (5 étapes).
- **Ma vérification :** j'ai relu et validé la fiche, puis le plan, **avant toute ligne de code**.

## 4. Implémentation, étape par étape

Ma demande était la même à chaque étape : **implémenter uniquement cette étape du plan, avec
ses tests, et me montrer le résultat.** Je vérifiais ensuite moi-même avant de valider le commit.

| Étape | Ce que j'ai demandé | Ce que j'ai vérifié avant le commit |
|---|---|---|
| 1. Clôture | Le propriétaire passe une réservation active à « terminée » | Relecture du service ; tests AC-01 verts |
| 2. Table `avis` | Migration avec `UNIQUE` par réservation et `CHECK` sur la note | Relecture de la migration ; descente puis remontée |
| 3. Laisser un avis | `POST /reservations/{id}/avis`, réservé à l'emprunteur d'un prêt terminé | Tests AC-02 verts ; codes 403, 404, 409, 422 vérifiés |
| 4. Réputation | Note moyenne et nombre d'avis sur l'annonce | Tests AC-03 verts |
| 5. Frontend | Bouton de clôture, formulaire d'avis, réputation sur l'annonce | Recette dans le navigateur |

## 5. Revues

- **Première revue (agent `relecteur`) :** une règle métier se trouvait dans le router, et
  aucun test ne vérifiait les contraintes de la base (retirer le `UNIQUE` ne faisait échouer
  aucun test). **J'ai fait corriger les deux**, et écarté deux remarques, avec leur raison dans
  [revue.md](revue.md).
- **Seconde revue, en contexte vierge :** j'ai voulu une relecture par un agent neuf, sans accès
  à nos échanges. Il a trouvé qu'un propriétaire pouvait noter son propre matériel.
- **Mes décisions :** corriger (refus 409 et test) ; ajouter le test de l'arrondi ; faire relire
  l'état après chaque appel dans deux tests ; écarter quatre remarques mineures, avec leur raison.
- **Ma vérification :** 210 tests verts ; retirer le contrôle ajouté fait échouer son test.

## 6. Pull requests

- La feature est passée par la pull request #1, et la correction par la pull request #5. J'ai
  fait publier les revues sur ces deux pull requests et validé chaque fusion.
