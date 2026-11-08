-- Schéma GearShare v2 : avis, tags, non-chevauchement des réservations, index des clés étrangères.
-- Joué après 01-schema.sql et 02-seed.sql, donc sur des tables déjà peuplées.

-- Règles 1 et 2 : un avis (note 1..5, commentaire optionnel) par réservation, au plus.
-- Pas de colonne auteur : l'auteur est l'emprunteur de la réservation, on ne le duplique pas.
CREATE TABLE avis (
    id             BIGSERIAL   PRIMARY KEY,
    reservation_id BIGINT      NOT NULL,
    note           SMALLINT    NOT NULL,
    commentaire    TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Supprimer une réservation supprime son avis : un avis n'a pas de sens sans elle.
    CONSTRAINT avis_reservation_fk FOREIGN KEY (reservation_id)
        REFERENCES reservations (id) ON DELETE CASCADE,
    -- UNIQUE crée aussi l'index sur la clé étrangère.
    CONSTRAINT avis_reservation_unique UNIQUE (reservation_id),
    CONSTRAINT avis_note_bornee CHECK (note BETWEEN 1 AND 5)
);
-- « Seulement après une réservation terminee » n'est PAS garanti ici : un CHECK ne peut pas lire
-- une autre table. C'est vérifié par l'application (voir REVIEW-schema.md).

-- Règle 3 : tags en relation plusieurs-à-plusieurs avec les items.
CREATE TABLE tags (
    id      BIGSERIAL   PRIMARY KEY,
    libelle VARCHAR(50) NOT NULL,
    CONSTRAINT tags_libelle_unique UNIQUE (libelle),
    -- Sans ce CHECK, « Velo » et « velo » seraient deux tags distincts malgré le UNIQUE.
    CONSTRAINT tags_libelle_minuscules CHECK (libelle = lower(libelle))
);

CREATE TABLE item_tags (
    item_id BIGINT NOT NULL,
    tag_id  BIGINT NOT NULL,
    CONSTRAINT item_tags_pk PRIMARY KEY (item_id, tag_id),
    CONSTRAINT item_tags_item_fk FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE CASCADE,
    CONSTRAINT item_tags_tag_fk FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
);
-- La clé primaire (item_id, tag_id) sert déjà les recherches par item_id ;
-- il faut un index à part pour retrouver les items d'un tag.
CREATE INDEX idx_item_tags_tag_id ON item_tags (tag_id);

-- Règle 4 : pas deux réservations ACTIVES qui se chevauchent sur le même item.
-- btree_gist permet de mélanger l'égalité (item_id) et le recouvrement de plages (&&) dans un
-- même index GiST. daterange(debut, fin) est semi-ouvert [debut, fin) : une réservation qui
-- commence le jour où la précédente se termine est acceptée.
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE reservations
    ADD CONSTRAINT reservations_sans_chevauchement
    EXCLUDE USING gist (item_id WITH =, daterange(date_debut, date_fin) WITH &&)
    WHERE (statut = 'active');

-- Index sur les clés étrangères de la v1 (PostgreSQL ne les crée pas automatiquement).
CREATE INDEX idx_items_owner_id ON items (owner_id);
CREATE INDEX idx_reservations_item_id ON reservations (item_id);
CREATE INDEX idx_reservations_borrower_id ON reservations (borrower_id);
