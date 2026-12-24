CREATE SCHEMA IF NOT EXISTS links;

-- user_id viene dal token JWT. Non c'è una chiave esterna verso auth.users:
-- ogni servizio conosce solo le proprie tabelle.
CREATE TABLE IF NOT EXISTS links.links (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    BIGINT NOT NULL,
    slug       TEXT NOT NULL UNIQUE,
    url        TEXT NOT NULL,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS links_user_idx ON links.links (user_id, id DESC);
