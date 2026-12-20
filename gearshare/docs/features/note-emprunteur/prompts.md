# Traces des prompts et itérations — Note de l'emprunteur

- **Mon rôle :** j'ai choisi la feature, demandé et comparé les options, tranché chaque
  décision, relu et validé la fiche puis le plan, et supervisé toute l'implémentation.
  **Chaque fois que l'assistant écrivait du code ou un document, je le vérifiais manuellement
  avant le commit** : relecture du diff, résultat des tests, comportement dans l'application.
- **Rôle de l'assistant IA :** assistant de code. Il proposait et exécutait ; il ne décidait pas.
- **Statut des traces :** synthèse fidèle de mes demandes et des itérations, rédigée à partir
  de mes échanges avec l'assistant. Les prompts ne sont pas reproduits mot pour mot.

## 1. Choix de la feature

- **Ma demande :** une deuxième feature à moi, utile au prêteur et cohérente avec les avis déjà
  livrés.
- **Itération :** l'assistant a listé des pistes ; **j'ai choisi « le prêteur note
  l'emprunteur »**, qui complète l'avis sur l'objet : l'emprunteur note l'objet, le prêteur note
  l'emprunteur.

## 2. Décisions de conception

- **Ma demande :** pour chaque point ouvert, les options possibles et leurs conséquences, avant
  d'écrire la moindre ligne de la fiche. Je voulais savoir quel serait le meilleur moyen de
  faire, puis décider moi-même.

| Question | Options étudiées | Ma décision | Ma raison |
|---|---|---|---|
| Stockage | Même table `avis` avec une colonne `cible`, ou nouvelle table | Même table + `cible` | Une seule logique d'avis ; unicité par réservation et par cible |
| Où noter, où voir la réputation | Dans « Mon historique », ou aussi sur la fiche de l'objet | Dans « Mon historique » | C'est là que le prêteur voit ses prêts terminés |
| Qui voit la réputation | Les prêteurs concernés, ou tout utilisateur connecté | Les prêteurs concernés | Ne pas exposer la réputation d'un étudiant à tous |
| Format | Note seule, ou note + commentaire | Note de 1 à 5 + commentaire optionnel | Même format que l'avis sur l'objet |

## 3. Fiche et plan

- **Ma demande :** rédiger la fiche avec mes décisions (2 user stories, 13 critères
  d'acceptation), puis un plan en 4 étapes.
- **Ma vérification :** j'ai relu la fiche et le plan, vérifié que chaque critère avait son test
  prévu et que la migration avait un retour arrière, puis je les ai validés **avant toute ligne
  de code**.

## 4. Implémentation, étape par étape

Ma demande était la même à chaque étape : **implémenter uniquement cette étape du plan, avec
ses tests, et me montrer le résultat.** Je vérifiais ensuite moi-même avant de valider le commit.

| Étape | Ce que j'ai demandé | Ce que j'ai vérifié avant le commit |
|---|---|---|
| 1. Cible des avis | Colonne `cible`, unicité (réservation, cible), migration écrite à la main | Relecture de la migration ; 186 tests verts ; `alembic check` ; migration descendue puis remontée avec des données réelles |
| 2. Noter l'emprunteur | Route `POST /reservations/{id}/note-emprunteur` et ses règles (403, 404, 409) | Relecture du service et des codes d'erreur ; 201 tests verts |
| 3. Réputation dans mes prêts | Moyenne et nombre de notes, sans N+1 | 205 tests verts ; nombre de requêtes compté : 5 pour 2 prêts comme pour 8 |
| 4. Frontend | Colonnes « Réputation » et « Ma note », formulaire sur les prêts terminés | Recette dans le navigateur : note 9 refusée, note 4 acceptée, l'emprunteur ne voit pas sa propre note |

## 5. Revue en contexte vierge

- **Ma demande :** faire relire la branche par un agent relecteur neuf, qui ne connaît que ses
  consignes (`.github/agents/relecteur.agent.md`), `AGENTS.md`, la fiche, le plan et le diff,
  en lecture seule, sans accès à nos échanges.
- **Itération :** il a trouvé un défaut que les 13 tests laissaient passer : un propriétaire
  pouvait se noter lui-même en réservant son propre objet.
- **Mes décisions :** corriger (refus 409 et test) ; ajouter les tests de l'arrondi et de la
  visibilité ; écarter trois remarques mineures, avec leur raison écrite dans
  [revue.md](revue.md).
- **Ma vérification :** 208 tests verts ; 7 tests de mutation, tous détectés.

## 6. Pull request

- J'ai fait publier la revue sur la pull request #4, puis j'ai validé la fusion.
