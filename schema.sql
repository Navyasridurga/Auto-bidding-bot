CREATE TABLE IF NOT EXISTS processed_posts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     TEXT    NOT NULL,
    platform    TEXT    NOT NULL CHECK (platform IN ('linkedin','x')),
    timestamp   TEXT    NOT NULL DEFAULT (datetime('now')),
    comment     TEXT,
    UNIQUE (post_id, platform)
);

CREATE INDEX IF NOT EXISTS idx_processed_platform_ts
    ON processed_posts (platform, timestamp);
