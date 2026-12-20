-- QuickPoll database schema (PostgreSQL)
-- The app creates these tables automatically on start (SQLAlchemy create_all),
-- this file documents them and can be run manually:  psql -U quizuser -d quizdb -f schema.sql

CREATE TABLE IF NOT EXISTS users (
    id             SERIAL PRIMARY KEY,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    is_admin       BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS polls (
    id          SERIAL PRIMARY KEY,
    question    VARCHAR(255) NOT NULL,
    kind        VARCHAR(10)  NOT NULL DEFAULT 'poll',   -- 'poll' | 'quiz'  (v1.1)
    created_by  INTEGER      REFERENCES users(id),
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS options (
    id       SERIAL PRIMARY KEY,
    poll_id  INTEGER      NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
    text     VARCHAR(150) NOT NULL,
    is_correct BOOLEAN    NOT NULL DEFAULT FALSE         -- quiz answer key (v1.1)
);

CREATE TABLE IF NOT EXISTS votes (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER     NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    poll_id    INTEGER     NOT NULL REFERENCES polls(id)   ON DELETE CASCADE,
    option_id  INTEGER     NOT NULL REFERENCES options(id) ON DELETE CASCADE,
    voted_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_one_vote_per_poll UNIQUE (user_id, poll_id)
);

-- v1.2: remembers which sample-question batches were already seeded
CREATE TABLE IF NOT EXISTS seed_batches (
    name        VARCHAR(50) PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_options_poll ON options(poll_id);
CREATE INDEX IF NOT EXISTS idx_votes_poll   ON votes(poll_id);
CREATE INDEX IF NOT EXISTS idx_votes_option ON votes(option_id);

-- Aggregated results query used by the results page (equivalent):
-- SELECT o.text, COUNT(v.id) AS votes,
--        ROUND(100.0 * COUNT(v.id) / NULLIF(SUM(COUNT(v.id)) OVER (), 0), 1) AS percent
-- FROM options o LEFT JOIN votes v ON v.option_id = o.id
-- WHERE o.poll_id = 1
-- GROUP BY o.id, o.text ORDER BY o.id;

-- Upgrade a v1.0 database by hand (the app also does this automatically on start):
-- ALTER TABLE polls   ADD COLUMN IF NOT EXISTS kind VARCHAR(10) NOT NULL DEFAULT 'poll';
-- ALTER TABLE options ADD COLUMN IF NOT EXISTS is_correct BOOLEAN NOT NULL DEFAULT FALSE;

-- Quiz score of one user:
-- SELECT SUM(CASE WHEN o.is_correct THEN 1 ELSE 0 END) AS correct, COUNT(*) AS answered
-- FROM votes v JOIN polls p ON p.id = v.poll_id JOIN options o ON o.id = v.option_id
-- WHERE p.kind = 'quiz' AND v.user_id = :user_id;

-- Leaderboard (v1.2):
-- SELECT u.username, SUM(CASE WHEN o.is_correct THEN 1 ELSE 0 END) AS correct, COUNT(*) AS answered
-- FROM votes v JOIN users u ON u.id = v.user_id JOIN polls p ON p.id = v.poll_id
-- JOIN options o ON o.id = v.option_id
-- WHERE p.kind = 'quiz' GROUP BY u.username ORDER BY correct DESC, answered ASC;
