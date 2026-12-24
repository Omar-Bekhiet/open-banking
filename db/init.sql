-- Local: Docker Compose runs this by itself the first time.
-- AWS: run it once from the jump server.
CREATE TABLE IF NOT EXISTS consents (
    partner_id text NOT NULL,
    bank_id    text NOT NULL,
    account_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (partner_id, bank_id, account_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         bigserial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    partner_id text NOT NULL,
    action     text NOT NULL,
    bank_id    text NOT NULL,
    account_id text NOT NULL,
    status     integer NOT NULL
);
