# Fiche feature — Avis sur les prêts terminés

**Statut** : validée
**Auteurs** : Ghita Bensaleh
**Date** : 30 novembre 2026

## 1. Le problème

- Les utilisateurs hésitent à emprunter du matériel à quelqu'un qu'ils ne connaissent pas : ils
  n'ont aucun moyen de savoir si un prêteur est fiable.
- Signal : lors d'une enquête, six utilisateurs sur dix disent hésiter à emprunter à un
  inconnu, et plusieurs prêteurs regrettent de ne pas pouvoir « se faire une réputation ».

## 2. L'hypothèse et la métrique

> *Si nous affichons sur chaque annonce l'avis des emprunteurs précédents, alors les étudiants
> emprunteront davantage à des prêteurs qu'ils ne connaissent pas.*

- **Métrique** : part des réservations faites sur une annonce qui a au moins un avis, comparée à
  celle des annonces sans avis, sur le mois qui suit la mise en ligne.

## 3. Les utilisateurs concernés

- **Emprunteur** : veut savoir, avant de réserver, si le prêteur et son matériel sont fiables ;
  après un prêt, veut pouvoir dire comment il s'est passé.
- **Prêteur (propriétaire du matériel)** : veut se constituer une réputation, et indiquer quand
  un prêt est terminé.
- **Visiteur** : consulte les annonces, connecté ou non.

## 4. User stories et critères d'acceptation

### US-01 — Clôturer un prêt

En tant que prêteur, je veux indiquer qu'un prêt de mon matériel est terminé afin que
l'emprunteur puisse laisser un avis.

```text
AC-01.1  Given une réservation active de mon matériel
         When  je la clôture
         Then  elle passe au statut « terminée »

AC-01.2  Given je ne suis pas connecté
         When  je demande à clôturer une réservation
         Then  la clôture est refusée et on me demande de me connecter

AC-01.3  Given une réservation active d'un matériel qui n'est pas le mien (j'en suis
               l'emprunteur, ou un tiers)
         When  je demande à la clôturer
         Then  la clôture est refusée parce que je n'en ai pas le droit, et la réservation
               reste active

AC-01.4  Given une réservation de mon matériel déjà annulée ou déjà terminée
         When  je demande à la clôturer
         Then  la clôture est refusée parce que la réservation n'est pas en cours

AC-01.5  Given une réservation qui n'existe pas
         When  je demande à la clôturer
         Then  on me répond qu'elle est introuvable
```

### US-02 — Laisser un avis

En tant qu'emprunteur, je veux noter un prêt terminé afin d'aider les autres étudiants à choisir
à qui emprunter.

```text
AC-02.1  Given un prêt terminé dont je suis l'emprunteur
         When  je laisse une note entière de 1 à 5, avec ou sans commentaire
         Then  mon avis est enregistré

AC-02.2  Given je ne suis pas connecté
         When  je laisse un avis
         Then  l'avis est refusé et on me demande de me connecter

AC-02.3  Given un prêt terminé dont je ne suis pas l'emprunteur (j'en suis le prêteur, ou
               un tiers)
         When  je laisse un avis
         Then  l'avis est refusé parce que je n'en ai pas le droit

AC-02.4  Given une réservation encore active, ou annulée
         When  son emprunteur laisse un avis
         Then  l'avis est refusé parce que le prêt n'est pas terminé

AC-02.5  Given un prêt terminé sur lequel j'ai déjà laissé un avis
         When  je laisse un second avis
         Then  il est refusé, et le premier avis reste inchangé

AC-02.6  Given un prêt terminé dont je suis l'emprunteur
         When  je laisse une note hors bornes (0, 6) ou non entière
         Then  l'avis est refusé comme invalide

AC-02.7  Given une réservation qui n'existe pas
         When  je laisse un avis
         Then  on me répond qu'elle est introuvable
```

### US-03 — Voir la réputation sur l'annonce

En tant qu'emprunteur, je veux voir la note moyenne et le nombre d'avis d'un matériel afin de
décider si je le réserve.

```text
AC-03.1  Given un matériel dont des prêts terminés ont reçu des avis
         When  je consulte son annonce
         Then  je vois la note moyenne et le nombre d'avis

AC-03.2  Given un matériel qui n'a encore reçu aucun avis
         When  je consulte son annonce
         Then  je vois qu'il n'a aucun avis, sans note moyenne

AC-03.3  Given je ne suis pas connecté
         When  je consulte une annonce
         Then  je vois quand même sa note moyenne et son nombre d'avis
```

## 5. Hors périmètre

- Modification ou suppression d'un avis.
- Notation de l'emprunteur par le prêteur.
- Modération des commentaires (signalement, masquage).
- Clôture automatique d'un prêt à sa date de fin.
- Affichage de la liste détaillée des commentaires et réputation agrégée par prêteur (toutes
  annonces confondues).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table `avis` : une ligne par réservation au plus (`UNIQUE`), note bornée (`CHECK` 1 à 5), clé étrangère vers `reservations`. Une migration Alembic avec `downgrade`. Le statut `terminee` existe déjà dans la contrainte `statut_valide`. |
| Modèle métier (règles, où elles sont vérifiées) | Clôture : propriétaire du matériel, réservation active (service des réservations). Avis : emprunteur, prêt terminé, un seul (service des avis, doublé par la contrainte `UNIQUE`). |
| API (routes, codes de statut) | Une transition de statut « terminée » sur les réservations ; une création d'avis sur une réservation ; la réputation ajoutée à la lecture d'un matériel. |
| Autorisation (qui a le droit de quoi) | Clôturer : propriétaire du matériel. Laisser un avis : emprunteur. Voir la réputation : tout le monde. Identité tirée du jeton. |
| Frontend (écrans, formulaires) | Fiche d'un matériel : note moyenne et nombre d'avis ; bouton « Clôturer » sur une réservation active ; formulaire d'avis sur une réservation terminée ; messages de refus. |
| Prérequis absents de l'existant | **Aucune route ne permet aujourd'hui de terminer une réservation** : le statut `terminee` existe en base, mais seule l'annulation est exposée. La clôture (US-01) est donc un prérequis des avis. |

### 6.2. Risques

- **Sécurité** : un avis déposé par quelqu'un qui n'a pas emprunté fausserait la réputation ;
  l'identité doit venir du jeton, jamais du corps de la requête.
- **Données existantes** : nouvelle table seulement, aucune donnée existante modifiée ; les
  réservations existantes ne sont pas clôturées automatiquement.
- **Performance** : la moyenne est calculée à la lecture d'une annonce (une requête d'agrégat
  par annonce consultée), négligeable au volume attendu.

### 6.3. Taille estimée

**M** : une table et une migration, deux règles métier avec leurs refus, trois points d'API, un
écran enrichi.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Quand un prêt est-il terminé ? | Le prêteur le clôture explicitement | Automatiquement à la date de fin | **A** : on ne note qu'un prêt réellement rendu ; la date de fin ne prouve pas que le matériel est revenu. |
| Qui peut laisser un avis ? | L'emprunteur seulement | Emprunteur et prêteur | **A** : c'est la réputation du prêteur qui manque ; la notation de l'emprunteur est une V2. |
| Combien d'avis par réservation ? | Un seul | Plusieurs | **Un seul**, garanti par la base : un avis par prêt rendu, impossible de gonfler une moyenne. |
| Un avis est-il modifiable ? | Non | Oui | **Non** pour le MVP : moins de cas à gérer, et pas de pression pour faire changer une note. |
| Contenu d'un avis | Note entière 1 à 5 + commentaire optionnel | Commentaire obligatoire | **A** : laisser un avis doit rester rapide. |
| Où vit la réputation ? | Calculée à la lecture (moyenne, nombre) | Stockée sur le matériel et mise à jour | **A** : pas de donnée dupliquée à resynchroniser ; le coût de calcul est négligeable ici. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02, US-03.
- **V2** : notation de l'emprunteur par le prêteur ; liste des commentaires sur l'annonce.
- **Plus tard / backlog** : réputation par prêteur, modération, clôture automatique.

## 9. Questions ouvertes

- Faut-il un délai maximum pour laisser un avis après la clôture ? (Non traité dans le MVP.)
