# QuickPoll — Quiz / Poll Web App (v1.1)

A lightweight web app where users log in, answer short polls and see aggregated results,
deployed in 4 stages: **VM → Docker → Kubernetes → Hybrid**.

**Stack:** Python 3.12 · Flask · SQLAlchemy · PostgreSQL 16 · Gunicorn · Nginx · Docker · Kubernetes (Minikube)

## Features
- Register / log in / log out (hashed passwords, protected routes)
- Two question types: **Poll** (opinion) and **Quiz** (one correct answer, instant feedback, personal score)
- Vote once per poll/quiz (enforced by a DB UNIQUE constraint)
- Live aggregated results: count, percentage, bar chart
- Admin: create polls or quizzes, delete them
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
│   ├── polls.py            # list, vote, results, admin
│   ├── templates/          # GUI (Jinja2)
│   └── static/style.css
├── tests/                  # 40 pytest tests (login + system + quiz)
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
python -m pytest -v            # 40 passed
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
