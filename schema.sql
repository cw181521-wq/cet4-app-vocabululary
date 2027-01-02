-- Cloudflare D1 schema for MorphoSyntax Pro cross-device incremental sync
-- Multi-user ready: every row is partitioned by user_id ('default' in single-user mode)

CREATE TABLE IF NOT EXISTS sync_meta (
  user_id TEXT PRIMARY KEY,          -- 'default' for single-user; hashed key / JWT sub for multi-user
  version INTEGER NOT NULL DEFAULT 1, -- Strictly monotonic optimistic-lock & delta-cursor version
  updated_at INTEGER NOT NULL,        -- Server-authoritative epoch ms (Date.now())
  meta_json TEXT NOT NULL             -- JSON: activity, notes, dailyUniqueMap, typingSession, prefs
);

CREATE TABLE IF NOT EXISTS word_stats (
  user_id TEXT NOT NULL,
  word TEXT NOT NULL,                 -- Lowercased normalized word key (deduplicated single copy)
  sync_ver INTEGER NOT NULL,          -- sync_meta.version when this word row was last updated
  last_reviewed INTEGER NOT NULL DEFAULT 0,
  data_json TEXT NOT NULL,            -- Compact per-word CRSE/Leitner stat JSON
  PRIMARY KEY (user_id, word)
);

CREATE INDEX IF NOT EXISTS idx_word_stats_user_ver
  ON word_stats (user_id, sync_ver);
