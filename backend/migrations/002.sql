CREATE TABLE IF NOT EXISTS rules (
    owner_id TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    delivery TEXT NOT NULL DEFAULT 'auto' CHECK(delivery IN ('auto','review')),
    signoff TEXT NOT NULL DEFAULT '',
    keep_days INTEGER NOT NULL DEFAULT 30 CHECK(keep_days BETWEEN 7 AND 90)
);
CREATE TABLE IF NOT EXISTS muted_senders (
    owner_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    sender TEXT NOT NULL,
    PRIMARY KEY (owner_id, sender)
);
CREATE TABLE IF NOT EXISTS drafts (
    id TEXT PRIMARY KEY,
    message_id TEXT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    proposed TEXT NOT NULL,
    decision TEXT NOT NULL CHECK(decision IN ('pending','sent','dismissed','expired')),
    created_at BIGINT NOT NULL,
    valid_until BIGINT NOT NULL,
    UNIQUE(message_id)
);
CREATE INDEX IF NOT EXISTS open_drafts ON drafts(decision, valid_until);
CREATE TABLE IF NOT EXISTS sync_state (
    connection_id TEXT PRIMARY KEY REFERENCES connections(id) ON DELETE CASCADE,
    page_token TEXT NOT NULL,
    last_synced BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS snippets (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    label TEXT NOT NULL,
    instructions TEXT NOT NULL,
    UNIQUE(owner_id, label)
);
