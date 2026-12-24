CREATE SCHEMA IF NOT EXISTS analytics;

-- id è quello assegnato da redirect-service all'evento: se RabbitMQ consegna
-- due volte lo stesso messaggio, la chiave primaria impedisce di contarlo due volte.
CREATE TABLE IF NOT EXISTS analytics.clicks (
    id         UUID PRIMARY KEY,
    link_id    BIGINT NOT NULL,
    user_id    BIGINT NOT NULL,
    clicked_at TIMESTAMPTZ NOT NULL,
    device     TEXT NOT NULL,
    browser    TEXT NOT NULL,
    referrer   TEXT
);

CREATE INDEX IF NOT EXISTS clicks_link_idx ON analytics.clicks (user_id, link_id, clicked_at);
