CREATE TABLE IF NOT EXISTS consent_requests (
    state_digest TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL UNIQUE REFERENCES accounts(id) ON DELETE CASCADE,
    deadline BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS grant_state (
    connection_id TEXT PRIMARY KEY REFERENCES connections(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK(status IN ('active','reconnect')),
    renew_at BIGINT NOT NULL,
    valid_until BIGINT NOT NULL,
    last_attempt BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS grant_renewal ON grant_state(status, renew_at);
