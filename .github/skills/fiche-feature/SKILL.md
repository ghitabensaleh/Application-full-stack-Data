---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  gearshare/docs/features/<nom>/fiche.md. À utiliser quand on demande de cadrer, spécifier,
  décrire, rédiger la spec ou la PRD d'une feature, ou quand on propose d'« ajouter »
  quelque chose à l'application, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur :
   le problème, les utilisateurs, les cas de refus, ce qui est hors périmètre.
2. Lis le code concerné (modèles, services, routers) pour remplir l'évaluation technique.
   Signale explicitement tout prérequis absent de l'existant.
3. Remplis gearshare/docs/templates/fiche-feature.md et écris le résultat dans
   gearshare/docs/features/<nom>/fiche.md, au statut « brouillon ».
4. Dans la section « Options et compromis », propose des options mais laisse la colonne
   « Décision » vide : c'est à moi de trancher.
5. Formule le problème sans solution, et donne à l'hypothèse une métrique mesurable.
6. Chaque user story a au moins un critère de refus (non connecté, pas le droit, ressource
   absente, doublon, donnée invalide).
7. Les critères d'acceptation décrivent ce que voit l'utilisateur : ni route, ni code HTTP,
   ni nom de table ou de fonction. Ils sont numérotés AC-<story>.<n>.
8. Ne propose aucun plan d'implémentation ni aucun code : ce n'est pas le rôle de la fiche.
9. Termine par les questions ouvertes qui restent, plutôt que de les trancher toi-même.
