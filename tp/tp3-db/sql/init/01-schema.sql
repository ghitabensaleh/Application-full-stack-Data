-- Schéma GearShare v1 : utilisateurs, matériel, réservations.

CREATE TABLE users (
    id            BIGSERIAL    PRIMARY KEY,
    email         VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    display_name  VARCHAR(80)  NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT users_email_unique UNIQUE (email)
);

CREATE TABLE items (
    id          BIGSERIAL     PRIMARY KEY,
    owner_id    BIGINT        NOT NULL,
    titre       VARCHAR(120)  NOT NULL,
    description TEXT,
    -- NUMERIC et non FLOAT : un montant doit être exact (0.1 + 0.2 = 0.3).
    tarif_jour  NUMERIC(8, 2) NOT NULL,
    disponible  BOOLEAN       NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT items_owner_fk FOREIGN KEY (owner_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT items_tarif_positif CHECK (tarif_jour > 0)
);

CREATE TABLE reservations (
    id          BIGSERIAL   PRIMARY KEY,
    item_id     BIGINT      NOT NULL,
    borrower_id BIGINT      NOT NULL,
    date_debut  DATE        NOT NULL,
    date_fin    DATE        NOT NULL,
    statut      VARCHAR(20) NOT NULL DEFAULT 'active',
    CONSTRAINT reservations_item_fk FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE CASCADE,
    -- Pas de ON DELETE : le défaut (NO ACTION) interdit de supprimer un emprunteur qui a un historique.
    CONSTRAINT reservations_borrower_fk FOREIGN KEY (borrower_id) REFERENCES users (id),
    CONSTRAINT dates_coherentes CHECK (date_fin > date_debut),
    CONSTRAINT statut_valide CHECK (statut IN ('active', 'annulee', 'terminee'))
);
