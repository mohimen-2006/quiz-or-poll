# Database & Database Structure

## 1. Database choice
| Item | Value |
|---|---|
| DBMS (production) | **PostgreSQL 16** |
| DBMS (dev / tests) | SQLite (automatic fallback when no `DB_HOST` is set; tests use in-memory SQLite) |
| Access layer | SQLAlchemy ORM via Flask-SQLAlchemy |
| Schema creation | Automatic on app start (`db.create_all()`), also documented in `db/schema.sql` |
| Connection config | Env vars `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (or a full `DATABASE_URL`) |
| Default DB / user | `quizdb` / `quizuser` / `quizpass` (change for production) |

**Why PostgreSQL?** It runs as a separate server process, so it can live in another container, pod or VM — this is
what makes the Docker, Kubernetes and Hybrid stages possible. SQLite is a single file and can't be shared across 3 replicas.

Where the DB lives in every stage:

| Stage | Database location | App connects to |
|---|---|---|
| 1. VM | PostgreSQL installed on the same Ubuntu VM | `127.0.0.1:5432` |
| 2. Docker | `postgres:16-alpine` container, volume `pgdata` | `db:5432` (service name on network `quiznet`) |
| 3. Kubernetes | `postgres` Deployment + 1Gi PVC | `postgres:5432` (ClusterIP Service) |
| 4. Hybrid | PostgreSQL on a separate VirtualBox VM | `vm-postgres:5432` → VM IP (selector-less Service + EndpointSlice) |

## 2. ER diagram

```mermaid
erDiagram
    USERS ||--o{ POLLS   : "creates (admin)"
    USERS ||--o{ VOTES   : casts
    POLLS ||--|{ OPTIONS : has
    POLLS ||--o{ VOTES   : receives
    OPTIONS ||--o{ VOTES : "is chosen in"

    USERS {
        int id PK
        varchar username UK
        varchar password_hash
        boolean is_admin
        timestamptz created_at
    }
    POLLS {
        int id PK
        varchar question
        varchar kind
        int created_by FK
        boolean is_active
        timestamptz created_at
    }
    OPTIONS {
        int id PK
        int poll_id FK
        varchar text
        boolean is_correct
    }
    VOTES {
        int id PK
        int user_id FK
        int poll_id FK
        int option_id FK
        timestamptz voted_at
    }
```

## 3. Data dictionary

### users
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | SERIAL | PK | User id |
| username | VARCHAR(50) | NOT NULL, UNIQUE | Login name (3–50 chars, letters/digits/_) |
| password_hash | VARCHAR(255) | NOT NULL | PBKDF2/scrypt hash (Werkzeug) — plain password is never stored |
| is_admin | BOOLEAN | NOT NULL, default FALSE | Admins can create/delete polls |
| created_at | TIMESTAMPTZ | NOT NULL, default now | Registration time |

### polls
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | SERIAL | PK | Poll id |
| question | VARCHAR(255) | NOT NULL | Poll question |
| kind | VARCHAR(10) | NOT NULL, default 'poll' | `poll` (opinion) or `quiz` (has a correct answer) — v1.1 |
| created_by | INTEGER | FK → users.id | Admin who created it |
| is_active | BOOLEAN | NOT NULL, default TRUE | Only active polls appear on the home page |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

### options
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | SERIAL | PK | Option id |
| poll_id | INTEGER | FK → polls.id ON DELETE CASCADE | Parent poll |
| text | VARCHAR(150) | NOT NULL | Option label |
| is_correct | BOOLEAN | NOT NULL, default FALSE | Quiz answer key: exactly one TRUE per quiz, all FALSE for a poll — v1.1 |

### votes
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | SERIAL | PK | Vote id |
| user_id | INTEGER | FK → users.id ON DELETE CASCADE | Voter |
| poll_id | INTEGER | FK → polls.id ON DELETE CASCADE | Poll |
| option_id | INTEGER | FK → options.id ON DELETE CASCADE | Chosen option |
| voted_at | TIMESTAMPTZ | NOT NULL | Vote time |
| — | — | **UNIQUE (user_id, poll_id)** | One vote per user per poll (enforced by the DB, even with 3 replicas racing) |

Indexes: `options(poll_id)`, `votes(poll_id)`, `votes(option_id)`.

## 4. Relationships
- One **user** casts many **votes**; one **admin user** creates many **polls**.
- One **poll** has 2..n **options** and receives many **votes**.
- One **option** is chosen in many **votes**.
- Deleting a poll cascades to its options and votes.

## 5. Normalization
The schema is in **3NF**: each table describes one entity, every non-key column depends only on the primary key,
and nothing is duplicated (vote counts are *computed*, never stored, so they can't go out of sync).

## 6. Aggregated results query
```sql
SELECT o.text,
       COUNT(v.id) AS votes,
       ROUND(100.0 * COUNT(v.id) / NULLIF(SUM(COUNT(v.id)) OVER (), 0), 1) AS percent
FROM options o
LEFT JOIN votes v ON v.option_id = o.id
WHERE o.poll_id = :poll_id
GROUP BY o.id, o.text
ORDER BY o.id;
```

## 6b. Quiz score query (v1.1)
```sql
SELECT SUM(CASE WHEN o.is_correct THEN 1 ELSE 0 END) AS correct,
       COUNT(*)                                       AS answered
FROM votes v
JOIN polls   p ON p.id = v.poll_id
JOIN options o ON o.id = v.option_id
WHERE p.kind = 'quiz' AND v.user_id = :user_id;
```
The score is computed from `votes` + `options.is_correct`, so no extra table is needed (still 3NF).

## 6c. Schema migration v1.0 → v1.1
`db.create_all()` only creates missing *tables*, never new *columns*. `migrate_schema()` in `app/__init__.py`
checks the live columns with SQLAlchemy `inspect()` and runs, only if missing:
```sql
ALTER TABLE polls   ADD COLUMN kind       VARCHAR(10) NOT NULL DEFAULT 'poll';
ALTER TABLE options ADD COLUMN is_correct BOOLEAN     NOT NULL DEFAULT FALSE;
```
Existing rows become normal polls. It is safe to run on every start and from several replicas.

## 7. Seed data
On first start the app creates:
- admin user `admin / admin123` (override with `ADMIN_USERNAME`, `ADMIN_PASSWORD`)
- 2 sample polls: "Which deployment method do you prefer?" and "Best database for small web apps?"
- 2 sample quizzes (v1.1): Kubernetes Deployment question and Docker Volume question
- v1.2 batch (`app/seed_data.py`): 10 more polls + 14 more quizzes → **12 polls, 16 quizzes** in total.
  Added once to new *and* existing databases; the batch name is stored in `seed_batches`
  so deleted sample questions are not re-created on restart.

### Table `seed_batches` (v1.2)
| Column | Type | Constraints | Description |
|---|---|---|---|
| name | VARCHAR(50) | PRIMARY KEY | Name of a seed batch already applied, e.g. `v1.2-more-questions` |
| applied_at | TIMESTAMPTZ | NOT NULL, default now | When it was applied |

## 8. Useful DB commands
```bash
# Docker
docker exec -it quiz-db psql -U quizuser -d quizdb -c "\dt"
docker exec -it quiz-db psql -U quizuser -d quizdb -c "SELECT * FROM votes;"
# Kubernetes
kubectl -n quickpoll exec -it deploy/postgres -- psql -U quizuser -d quizdb -c "\dt"
# Backup / restore
docker exec quiz-db pg_dump -U quizuser quizdb > backup.sql
cat backup.sql | docker exec -i quiz-db psql -U quizuser -d quizdb
```
