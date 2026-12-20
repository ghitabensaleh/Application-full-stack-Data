# Fiche feature — Le prêteur note l'emprunteur

**Statut** : validée
**Auteurs** : Ghita Bensaleh
**Date** : 18 décembre 2026

## 1. Le problème

- Un prêteur ne sait rien de la personne à qui il prête : seuls les objets ont une réputation.
  Un emprunteur qui rend le matériel en retard ou abîmé n'en garde aucune trace.
- Signal : la feature avis ne va que dans un sens (l'emprunteur note le prêt), et le TP de la
  séance 6 cite la notation de l'emprunteur par le prêteur comme V2 naturelle.

## 2. L'hypothèse et la métrique

> *Si le prêteur voit la réputation de l'emprunteur dans ses prêts, alors il prêtera plus
> sereinement, et les emprunteurs soigneront davantage le matériel.*

- **Métrique** : part des prêts terminés notés par le prêteur, et évolution de la note moyenne
  des emprunteurs sur un semestre.

## 3. Les utilisateurs concernés

- **Prêteur (propriétaire du matériel)** : veut noter la personne à qui il a prêté, et voir la
  réputation des emprunteurs de son matériel.
- **Emprunteur** : est noté ; il ne note pas ici (c'est la feature avis).

## 4. User stories et critères d'acceptation

### US-01 — Noter l'emprunteur d'un prêt terminé

En tant que prêteur, je veux noter l'emprunteur d'un prêt terminé afin de garder une trace de
la façon dont il a traité mon matériel.

```text
AC-01.1  Given un prêt de mon matériel est terminé
         When  je donne une note de 1 à 5 à l'emprunteur, avec ou sans commentaire
         Then  la note est enregistrée et on me le confirme

AC-01.2  Given je ne suis pas connecté
         When  je veux noter un emprunteur
         Then  l'accès est refusé et on me demande de me connecter

AC-01.3  Given le prêt ne concerne pas mon matériel (j'en suis l'emprunteur, ou un tiers)
         When  je veux noter l'emprunteur
         Then  c'est refusé : je n'en ai pas le droit

AC-01.4  Given le prêt n'est pas terminé (en cours ou annulé)
         When  je veux noter l'emprunteur
         Then  c'est refusé avec un message qui explique pourquoi

AC-01.5  Given j'ai déjà noté l'emprunteur de ce prêt
         When  je veux le noter une seconde fois
         Then  c'est refusé : une seule note par prêt

AC-01.6  Given je donne une note qui n'est pas un entier de 1 à 5
         When  je l'envoie
         Then  c'est refusé avec un message sur la note

AC-01.7  Given le prêt n'existe pas
         When  je veux noter l'emprunteur
         Then  on m'indique que le prêt est introuvable

AC-01.8  Given l'emprunteur a déjà laissé son avis sur ce prêt
         When  je note l'emprunteur de ce même prêt
         Then  ma note est acceptée : l'avis de l'emprunteur et la note du prêteur coexistent
```

### US-02 — Voir la réputation des emprunteurs de mon matériel

En tant que prêteur, je veux voir la réputation de chaque emprunteur dans mes prêts afin de
savoir à qui je prête.

```text
AC-02.1  Given un emprunteur de mon matériel a été noté par des prêteurs
         When  je consulte mes prêts
         Then  je vois, à côté de son nom, sa note moyenne et le nombre de notes reçues,
               toutes celles reçues comme emprunteur, de tous les prêteurs

AC-02.2  Given un emprunteur de mon matériel n'a jamais été noté
         When  je consulte mes prêts
         Then  on m'indique qu'il n'a pas encore de note

AC-02.3  Given un prêt terminé de mon matériel
         When  je consulte mes prêts
         Then  je vois si j'ai déjà noté l'emprunteur de ce prêt ; sinon je peux le noter

AC-02.4  Given des avis sur des objets et des notes d'emprunteurs existent
         When  je consulte la note d'un objet ou celle d'un emprunteur
         Then  chacune ne compte que ses propres notes : les deux ne se mélangent pas

AC-02.5  Given je ne suis pas connecté
         When  je demande mes prêts
         Then  l'accès est refusé et on me demande de me connecter
```

## 5. Hors périmètre

- Voir sa propre réputation d'emprunteur, ou celle d'un utilisateur quelconque : la réputation
  n'est montrée qu'aux prêteurs, dans leurs prêts.
- Bloquer ou filtrer les réservations selon la réputation de l'emprunteur.
- Modifier ou supprimer une note, répondre à une note.
- Afficher la réputation de l'emprunteur sur la fiche de l'objet.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | La table `avis` reçoit une colonne `cible` (« objet » ou « emprunteur »), avec un `CHECK`. L'unicité passe d'« un avis par réservation » à « un avis par réservation et par cible ». Migration sur une table existante : les avis déjà en base deviennent des avis sur l'objet, aucun n'est perdu. |
| Modèle métier (règles, où elles sont vérifiées) | Noter l'emprunteur : réservé au propriétaire de l'objet, prêt terminé, une seule fois. La note moyenne d'un objet ne compte que les avis sur l'objet. |
| API (routes, codes de statut) | Une création de note d'emprunteur sur une réservation (201, 401, 403, 404, 409, 422). La lecture « mes prêts » ajoute la réputation de l'emprunteur et indique si le prêt est déjà noté. |
| Autorisation (qui a le droit de quoi) | Le propriétaire de l'objet note ; l'emprunteur et les tiers sont refusés (403). C'est l'inverse de la feature avis. |
| Frontend (écrans, formulaires) | Dans « Mon historique », section des prêts : la réputation à côté du nom, et un formulaire de note sur chaque prêt terminé pas encore noté. |
| Prérequis absents de l'existant | Aucun : la clôture d'un prêt et la page d'historique existent déjà. |

### 6.2. Risques

- **Données existantes** : la migration modifie une table qui contient des données. Les avis
  existants doivent rester valides et compter pour la note de leur objet. Le `downgrade()` ne
  peut pas garder les notes d'emprunteurs : l'ancienne contrainte n'admet qu'un avis par
  réservation.
- **Régression** : la note moyenne d'un objet ne doit pas absorber les notes d'emprunteurs.
- **Performance** : la réputation de chaque emprunteur de la liste doit être calculée en une
  requête, pas une par ligne (N+1).
- **Sécurité** : l'auteur vient du jeton ; l'email de l'emprunteur n'est toujours pas exposé.

### 6.3. Taille estimée

**M** : une migration sur une table existante, une règle d'autorisation nouvelle, un agrégat,
un formulaire.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Stockage | Même table `avis`, avec une colonne `cible` et une unicité par réservation et par cible | Une nouvelle table pour les notes d'emprunteurs | **A** : une note est une note, quelle que soit sa cible ; on réutilise le schéma de validation et le repository. La contrainte d'unicité dit exactement la règle : une note par prêt et par sens. |
| Où noter et voir la réputation | Dans « Mon historique », section des prêts | Aussi sur la fiche de l'objet | **A** : le prêteur y voit déjà ses prêts et leurs emprunteurs ; la fiche de l'objet reste inchangée. |
| Qui voit la réputation | Les prêteurs, pour les emprunteurs de leur matériel | Tout utilisateur connecté, pour n'importe qui | **A** : on n'expose pas une donnée sur une personne à tous les utilisateurs. |
| Contenu de la note | Note de 1 à 5 et commentaire facultatif | Note seule | **A** : mêmes règles que l'avis sur un prêt, et le commentaire explique une mauvaise note. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02.
- **V2** : l'emprunteur voit sa propre réputation ; réputation visible sur la fiche de l'objet.
- **Plus tard / backlog** : refuser une réservation à un emprunteur mal noté.

## 9. Questions ouvertes

- Faut-il afficher les commentaires des autres prêteurs, et pas seulement la moyenne ? (Hors
  MVP : seule la moyenne et le nombre de notes sont affichés.)
