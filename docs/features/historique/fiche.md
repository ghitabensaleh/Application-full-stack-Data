# Fiche feature — Historique de mes prêts

**Statut** : validée
**Auteurs** : Ghita Bensaleh
**Date** : 17 décembre 2026

## 1. Le problème

- Un utilisateur ne peut pas retrouver ses propres réservations : pour savoir ce qu'il a emprunté,
  ou qui a emprunté son matériel, il doit ouvrir chaque annonce une par une.
- Signal : le sujet de GearShare prévoit de « consulter son historique de prêts », et l'API
  n'offre aujourd'hui qu'une liste de toutes les réservations, filtrable par objet mais pas par
  utilisateur.

## 2. L'hypothèse et la métrique

> *Si chaque utilisateur retrouve en un seul endroit ses emprunts et les prêts de son matériel,
> alors il suivra et clôturera ses prêts sans avoir à parcourir les annonces.*

- **Métrique** : part des prêts clôturés dans la semaine qui suit leur date de fin, avant et après
  la mise en ligne.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut voir ce qu'il a réservé, quand, et où en est chaque réservation.
- **Prêteur (propriétaire du matériel)** : veut voir qui a réservé son matériel, quand, et dans
  quel état est chaque prêt.

## 4. User stories et critères d'acceptation

### US-01 — Voir mes emprunts

En tant qu'emprunteur, je veux voir la liste de mes réservations afin de suivre ce que j'ai
emprunté.

```text
AC-01.1  Given j'ai réservé plusieurs objets
         When  je consulte mon historique
         Then  je vois chacune de mes réservations avec le titre de l'objet, les dates et le
               statut, les plus récentes en premier

AC-01.2  Given d'autres utilisateurs ont des réservations
         When  je consulte mes emprunts
         Then  je ne vois aucune réservation qui n'est pas la mienne

AC-01.3  Given je ne suis pas connecté
         When  je demande mon historique
         Then  l'accès est refusé et on me demande de me connecter

AC-01.4  Given je n'ai jamais rien réservé
         When  je consulte mes emprunts
         Then  on m'indique que je n'ai aucun emprunt
```

### US-02 — Voir les prêts de mon matériel

En tant que prêteur, je veux voir les réservations faites sur mon matériel afin de savoir qui
l'emprunte et quand.

```text
AC-02.1  Given d'autres utilisateurs ont réservé mon matériel
         When  je consulte mes prêts
         Then  je vois chaque réservation avec le titre de l'objet, le nom de l'emprunteur, les
               dates et le statut, les plus récentes en premier

AC-02.2  Given des réservations existent sur du matériel qui n'est pas le mien (y compris celles
               que j'ai faites moi-même)
         When  je consulte mes prêts
         Then  elles n'y apparaissent pas

AC-02.3  Given je ne suis pas connecté
         When  je demande mes prêts
         Then  l'accès est refusé et on me demande de me connecter

AC-02.4  Given personne n'a jamais réservé mon matériel
         When  je consulte mes prêts
         Then  on m'indique que je n'ai aucun prêt
```

## 5. Hors périmètre

- Filtrer ou trier l'historique autrement que par date (par statut, par objet).
- Exporter l'historique.
- Restreindre la liste générale des réservations (aujourd'hui visible par tout utilisateur
  connecté) : c'est un problème réel, mais distinct de cette feature.
- Statistiques (nombre de prêts, revenus potentiels).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucune : les réservations et leurs liens (objet, emprunteur, propriétaire de l'objet) existent déjà. Pas de migration. |
| Modèle métier (règles, où elles sont vérifiées) | Une seule règle : on ne lit que ses propres réservations ; l'utilisateur vient du jeton. |
| API (routes, codes de statut) | Une lecture de « mes emprunts » et une de « mes prêts », réservées aux utilisateurs connectés (401 sinon). La réponse inclut le titre de l'objet et, pour les prêts, le nom affiché de l'emprunteur. |
| Autorisation (qui a le droit de quoi) | Tout utilisateur connecté, sur ses propres données uniquement. |
| Frontend (écrans, formulaires) | Une page « Mon historique » avec deux tableaux, et un lien dans la barre de navigation quand on est connecté. |
| Prérequis absents de l'existant | Aucune lecture des réservations par utilisateur : la liste actuelle ne filtre que par objet. |

### 6.2. Risques

- **Sécurité** : l'utilisateur doit venir du jeton, jamais d'un paramètre ; sinon n'importe qui
  lirait l'historique d'un autre. Le nom de l'emprunteur montré au prêteur ne doit pas exposer son
  email.
- **Données existantes** : lecture seule, aucune donnée modifiée.
- **Performance** : la liste charge l'objet (et l'emprunteur) de chaque réservation : à charger
  en une requête pour éviter un N+1.

### 6.3. Taille estimée

**S** : pas de migration, deux lectures, une page.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Forme de l'API | Deux routes sous le compte : « mes emprunts » et « mes prêts » | Un paramètre `role` sur la liste générale des réservations | **A** : l'utilisateur vient du jeton et aucun paramètre ne désigne qui l'on regarde, donc on ne peut pas demander l'historique d'un autre ; la liste générale reste inchangée. |
| Statuts affichés | Tous (active, annulée, terminée) | Seulement les prêts terminés | **A** : l'historique sert aussi à suivre les prêts en cours. |
| Volume | Les 50 plus récentes | Tout l'historique, paginé | **A** : suffisant pour des prêts entre étudiants ; la pagination est renvoyée en V2. |
| Ce que le prêteur voit de l'emprunteur | Son nom affiché | Son nom et son email | **A** : jamais d'email dans la représentation d'une autre ressource, comme le propriétaire sur une annonce. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02.
- **V2** : filtres par statut et par objet ; actions depuis l'historique (annuler, clôturer).
- **Plus tard / backlog** : statistiques, export.

## 9. Questions ouvertes

- La liste générale des réservations doit-elle rester visible par tout utilisateur connecté ?
  (Hors périmètre ici, à traiter dans une feature dédiée.)
