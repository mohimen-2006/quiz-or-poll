# QuickPoll — Quiz / Poll Web App (v1.2)

A lightweight web app where users log in, answer short polls and see aggregated results,
deployed in 4 stages: **VM → Docker → Kubernetes → Hybrid**.

**Stack:** Python 3.12 · Flask · SQLAlchemy · PostgreSQL 16 · Gunicorn · Nginx · Docker · Kubernetes (Minikube)

## Features
- Register / log in / log out (hashed passwords, protected routes)
- Two question types: **Poll** (opinion) and **Quiz** (one correct answer, instant feedback, personal score)
- Vote once per poll/quiz (enforced by a DB UNIQUE constraint)
- Live aggregated results: count, percentage, bar chart
- Admin: create polls or quizzes (up to 6 options), delete them
- **v1.2 pages:** Polls page, Quizzes page (progress + score), Leaderboard, My answers
- **v1.2 content:** 12 sample polls + 16 sample quizzes, "Next quiz →" button after answering
- `/healthz` endpoint (app + DB) for Kubernetes probes
- Footer shows which host/pod served the request (to demo load balancing)

## Project structure
```
quiz-poll-app/
├── app/                    # Flask application
│   ├── __init__.py         # app factory, /healthz, DB init + seed
│   ├── config.py           # env-var based config (DB_HOST, ...)
│   ├── models.py           # User, Poll, Option, Vote
│   ├── auth.py             # register / login / logout
│   ├── polls.py            # home, polls, quizzes, leaderboard, my answers, vote, results, admin
│   ├── seed_data.py        # sample polls & quizzes (v1.2)
│   ├── templates/          # GUI (Jinja2)
│   └── static/style.css
├── tests/                  # 52 pytest tests (login + system + quiz + pages)
├── db/schema.sql           # PostgreSQL schema
├── deploy/vm/              # Stage 1 + Stage 4 DB VM scripts, nginx, systemd
├── Dockerfile
├── docker-compose.yml      # Stage 2
├── k8s/                    # Stage 3 manifests
│   └── hybrid/             # Stage 4 external DB
├── docs/
│   ├── DB_STRUCTURE.md     # DB + ERD + data dictionary
│   ├── GUI.md              # screens + screenshots
│   ├── GIT.md              # git workflow
│   ├── TEST_CASES.md       # login + system test cases
│   └── DEPLOYMENT.md       # step-by-step for all 4 stages
├── wsgi.py
└── requirements.txt
```

## Quick start
```bash
pip install -r requirements.txt
python wsgi.py                 # http://localhost:5000  — admin / admin123
python -m pytest -v            # 52 passed
docker compose up -d --build   # http://localhost:8080
```
See **docs/DEPLOYMENT.md** for the VM, Kubernetes and Hybrid stages.

## Configuration (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `DB_HOST` | *(unset → SQLite)* | PostgreSQL host |
| `DB_PORT` | 5432 | |
| `DB_NAME` | quizdb | |
| `DB_USER` / `DB_PASSWORD` | quizuser / quizpass | |
| `DATABASE_URL` | — | Full SQLAlchemy URL (overrides the above) |
| `SECRET_KEY` | dev value | Session signing key — change in production |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | admin / admin123 | Seeded admin account |

## Pages (v1.2)
| URL | Page | Login |
|---|---|---|
| `/` | Home — all polls & quizzes | no |
| `/polls` | Polls only, vote count, your progress, "Vote on next poll" | no |
| `/quizzes` | Quizzes only, progress bar, score, accuracy, "Start / Continue quiz" | no |
| `/leaderboard` | Users ranked by correct quiz answers, then accuracy | no |
| `/me` | My answers — every quiz (right / wrong + correct answer) and poll vote | yes |
| `/poll/<id>` · `/poll/<id>/results` | Vote / results (+ "Next quiz →") | vote: yes |
| `/admin/polls/new` | Create poll or quiz | admin |
