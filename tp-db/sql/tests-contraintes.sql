-- TP3, étape 6.3 : chaque INSERT ci-dessous DOIT échouer, en nommant la contrainte attendue.
-- À jouer sur une base fraîche : docker compose exec -T db psql -U gearshare -d gearshare < sql/tests-contraintes.sql
-- Le message obtenu est recopié sous chaque instruction.

-- Préparation (doit réussir) : la réservation 1 est terminee, on y attache un avis et un tag.
INSERT INTO avis (reservation_id, note, commentaire) VALUES (1, 5, 'Vélo impeccable');
INSERT INTO tags (libelle) VALUES ('velo'), ('sport');
INSERT INTO item_tags (item_id, tag_id) VALUES (1, 1), (1, 2);

-- 1. Note hors bornes.
INSERT INTO avis (reservation_id, note) VALUES (2, 6);
-- ERROR:  new row for relation "avis" violates check constraint "avis_note_bornee"

-- 2. Deuxième avis sur la même réservation.
INSERT INTO avis (reservation_id, note) VALUES (1, 3);
-- ERROR:  duplicate key value violates unique constraint "avis_reservation_unique"

-- 3. Deux tags de même libellé.
INSERT INTO tags (libelle) VALUES ('velo');
-- ERROR:  duplicate key value violates unique constraint "tags_libelle_unique"

-- 4. Avis sur une réservation inexistante.
INSERT INTO avis (reservation_id, note) VALUES (999, 4);
-- ERROR:  insert or update on table "avis" violates foreign key constraint "avis_reservation_fk"

-- 5. Tag en majuscules (contournerait le UNIQUE sans le CHECK).
INSERT INTO tags (libelle) VALUES ('Velo');
-- ERROR:  new row for relation "tags" violates check constraint "tags_libelle_minuscules"

-- 6. Le même tag deux fois sur le même item.
INSERT INTO item_tags (item_id, tag_id) VALUES (1, 1);
-- ERROR:  duplicate key value violates unique constraint "item_tags_pk"

-- 7. Réservation active qui chevauche la réservation 2 (Tente, du 10 au 12 septembre).
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin) VALUES (3, 3, '2026-09-11', '2026-09-14');
-- ERROR:  conflicting key value violates exclusion constraint "reservations_sans_chevauchement"

-- Contre-épreuves, qui DOIVENT réussir (la contrainte n'est pas trop large) :
-- a) réservation qui commence le jour où la précédente se termine ;
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin) VALUES (3, 3, '2026-09-12', '2026-09-14');
-- b) même créneau qu'une réservation, mais annulée : seules les actives sont concernées.
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin, statut) VALUES (4, 1, '2026-09-16', '2026-09-18', 'annulee');
