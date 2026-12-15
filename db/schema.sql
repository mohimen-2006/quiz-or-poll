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
    created_by  INTEGER      REFERENCES users(id),
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS options (
    id       SERIAL PRIMARY KEY,
    poll_id  INTEGER      NOT NULL REFERENCES polls(id) ON DELETE CASCADE,
    text     VARCHAR(150) NOT NULL
);

CREATE TABLE IF NOT EXISTS votes (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER     NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    poll_id    INTEGER     NOT NULL REFERENCES polls(id)   ON DELETE CASCADE,
    option_id  INTEGER     NOT NULL REFERENCES options(id) ON DELETE CASCADE,
    voted_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_one_vote_per_poll UNIQUE (user_id, poll_id)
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
