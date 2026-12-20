# Test Cases — Login & System

Every case below is also automated with **pytest** (`tests/test_login.py`, `tests/test_system.py`).
Run them all with:

```bash
pip install -r requirements.txt
python -m pytest -v
```
Result of the last run: **52 passed, 0 failed** (v1.2).

Test data: user `student1 / secret123`, admin `admin / admin123`, 12 seeded polls + 16 seeded quizzes (v1.2).

---

## A. Login / Authentication test cases

| ID | Title | Preconditions | Steps | Test data | Expected result | Actual | Status |
|---|---|---|---|---|---|---|---|
| TC-L01 | Login page loads | App running | Open `/login` | — | Page shows Username, Password fields and "Log in" button (HTTP 200) | As expected | Pass |
| TC-L02 | Valid login | User exists | Enter valid username + password, click Log in | student1 / secret123 | Redirect to Polls page, "Welcome, student1!" shown, "Log out" visible in nav | As expected | Pass |
| TC-L03 | Wrong password | User exists | Enter valid username + wrong password | student1 / wrongpass | Stay on login, error "Invalid username or password." (HTTP 401) | As expected | Pass |
| TC-L04 | Unknown username | — | Enter a username that doesn't exist | ghost / whatever1 | Same generic error (doesn't reveal which field is wrong), HTTP 401 | As expected | Pass |
| TC-L05 | Empty fields | — | Click Log in with both fields empty | "" / "" | Error "Username and password are required." (HTTP 400) | As expected | Pass |
| TC-L06 | Username is case-sensitive | User exists | Log in with different letter case | STUDENT1 / secret123 | Login rejected (HTTP 401) | As expected | Pass |
| TC-L07 | SQL injection attempt | — | Enter SQL injection string in both fields | `' OR '1'='1` | Login rejected, no session created (ORM uses parameterised queries) | As expected | Pass |
| TC-L08 | Logout | Logged in | Click Log out, then open a protected page | — | "You have been logged out." shown; protected page redirects to login | As expected | Pass |
| TC-L09 | Protected page without login | Not logged in | Open `/poll/1` directly | — | Redirect (302) to `/login?next=/poll/1` | As expected | Pass |
| TC-L10 | Redirect back after login | Not logged in | Open `/poll/1` → login | student1 / secret123 | After login user lands on `/poll/1` | As expected | Pass |
| TC-L11 | Open-redirect blocked | — | Login with `?next=//evil.com` | student1 / secret123 | Redirects to `/` not to external site | As expected | Pass |
| TC-L12 | Password stored hashed | User exists | Inspect `users.password_hash` in DB | — | Value is a hash, not "secret123" | As expected | Pass |

### Registration (supports login)
| ID | Title | Steps | Test data | Expected result | Status |
|---|---|---|---|---|---|
| TC-R01 | Register new user | Fill form → Sign up → log in | newuser / abc123 / abc123 | "Account created…" then login works | Pass |
| TC-R02 | Duplicate username | Register an existing name | student1 | "Username already taken." (400) | Pass |
| TC-R03 | Short password | Password < 6 chars | abc / 123 | "Password must be at least 6 characters." (400) | Pass |
| TC-R04 | Passwords don't match | Different confirm | abc123 / abc124 | "Passwords do not match." (400) | Pass |

---

## B. System test cases (end-to-end flows)

| ID | Title | Preconditions | Steps | Expected result | Status |
|---|---|---|---|---|---|
| TC-S01 | Health check (app + DB) | App & DB running | `GET /healthz` | `{"status":"ok","db":"up"}` HTTP 200 (used by K8s probes) | Pass |
| TC-S02 | Home lists active polls | Seed data | Open `/` | Both sample polls displayed with option & vote counts | Pass |
| TC-S03 | Vote and view results | Logged in | Open poll → choose option → Submit | "Your vote was recorded.", results page, my option marked "(your vote)", total = 1 | Pass |
| TC-S04 | Cannot vote twice | Already voted | Submit another vote on same poll | "You already voted on this poll.", DB still has 1 vote (UNIQUE constraint) | Pass |
| TC-S05 | Submit without selecting | Logged in | Click Submit with no option | "Please choose one of the options." (400), nothing saved | Pass |
| TC-S06 | Tampered option id | Logged in | POST option id that belongs to another poll | Rejected (400) | Pass |
| TC-S07 | Aggregation correctness | 3 users | Users vote A, A, B | Total 3; A = 2 · 66.7%, B = 1 · 33.3% | Pass |
| TC-S08 | Results with zero votes | — | Open results of a new poll | Page loads, total 0, all bars 0% (no division-by-zero) | Pass |
| TC-S09 | Admin creates poll | Logged in as admin | New poll → question + 2 options (+1 empty) | "Poll created.", poll appears on home; empty option ignored | Pass |
| TC-S10 | Poll validation | Admin | Create poll with 1 option | "A poll needs at least 2 options." (400) | Pass |
| TC-S11 | Authorization | Normal user | Open `/admin/polls/new` | "Admins only.", redirected | Pass |
| TC-S12 | Delete cascades | Admin, poll has votes | Delete poll | Poll, its options and votes removed from DB | Pass |
| TC-S13 | Unknown poll | Logged in | Open `/poll/9999` and its results | HTTP 404 | Pass |

---

## B2. Quiz mode test cases (v1.1) — `tests/test_quiz.py`

| ID | Title | Preconditions | Steps | Expected result | Status |
|---|---|---|---|---|---|
| TC-Q01 | Sample quizzes seeded | Fresh DB | Open `/` | 16 cards tagged QUIZ (v1.2), each with exactly 1 correct option | Pass |
| TC-Q02 | Correct answer | Logged in | Answer quiz with the right option | "Correct answer! ✅", correct option marked "✓ correct answer" | Pass |
| TC-Q03 | Wrong answer | Logged in | Answer quiz with a wrong option | "Wrong answer…", my answer bar red, correct one green | Pass |
| TC-Q04 | Answer key hidden | Logged in, not answered | Open quiz results | Correct answer NOT shown, hint "Answer the quiz to see the correct answer." | Pass |
| TC-Q05 | Personal score | Logged in | Answer quiz 1 right, quiz 2 wrong, open `/` | "Quiz score: 1 / 2" | Pass |
| TC-Q06 | Class correct-rate | 4 users | 3 right + 1 wrong | Results: total 4, "75.0% answered correctly" | Pass |
| TC-Q07 | Admin creates quiz | Admin | Type = Quiz, options 3/4/5, tick "4" | "Quiz created.", stored with `kind='quiz'`, correct = "4" | Pass |
| TC-Q08 | Quiz without key | Admin | Type = Quiz, no correct ticked | "A quiz needs a correct answer…" (400) | Pass |
| TC-Q09 | Key on empty option | Admin | Tick the circle of an empty option | Rejected (400) | Pass |
| TC-Q10 | Poll ignores key | Admin | Type = Poll with a ticked circle | Saved as poll, no correct option | Pass |
| TC-Q11 | Upgrade v1.0 DB | DB created by v1.0 | Start app on it | Columns added, old poll kept as `poll`, 16 quizzes + 10 new polls seeded | Pass |

## B3. New pages test cases (v1.2) — `tests/test_pages.py`

| ID | Title | Preconditions | Steps | Expected result | Status |
|---|---|---|---|---|---|
| TC-P01 | More questions seeded | Fresh DB | Count polls / quizzes | 12 polls, 16 quizzes, each quiz has exactly 1 correct option, batch recorded | Pass |
| TC-P02 | Polls page | — | Open `/polls` | 12 polls, only POLL tags | Pass |
| TC-P03 | Quizzes page (guest) | Not logged in | Open `/quizzes` | 16 quizzes, only QUIZ tags, "Log in to answer…" | Pass |
| TC-P04 | Quiz progress | Logged in | Answer 2 quizzes (1 right, 1 wrong) | "2 / 16" answered, 1 correct, button changes Start → Continue | Pass |
| TC-P05 | Empty leaderboard | No quiz answers | Open `/leaderboard` | "No one has answered a quiz yet" | Pass |
| TC-P06 | Leaderboard order | 2 users | student1 1 right, student2 2 right | student2 listed above student1, "(you)" shown | Pass |
| TC-P07 | My answers needs login | Not logged in | Open `/me` | Redirect to `/login` | Pass |
| TC-P08 | My answers history | Logged in | Answer 1 quiz wrong + 1 poll | Row shows "Wrong" + correct answer, poll vote listed | Pass |
| TC-P09 | Next quiz button | Logged in | Answer a quiz | Results page shows "Next quiz →" | Pass |
| TC-P10 | Navigation | — | Open `/` (guest, then logged in) | Links to Polls, Quizzes, Leaderboard; "My answers" after login | Pass |
| TC-P11 | Deleted sample stays deleted | Admin deleted a seeded quiz | Restart app | Quiz is not re-created | Pass |
| TC-P12 | 6 option fields | Admin | Open create form | 6 option inputs | Pass |

---

## C. Deployment / infrastructure test cases (manual)

| ID | Stage | Steps | Expected result |
|---|---|---|---|
| TC-D01 | VM | `curl http://<vm-ip>/healthz` | 200 OK through Nginx |
| TC-D02 | VM | `sudo systemctl restart quizapp` then reload page | App back within seconds (systemd `Restart=always`) |
| TC-D03 | Docker | `docker compose up -d` → vote → `docker compose down` → `up -d` | Votes still there (named volume `pgdata`) |
| TC-D04 | Docker | `docker network inspect quiz-poll-app_quiznet` | Both `quiz-web` and `quiz-db` attached |
| TC-D05 | K8s scaling | `kubectl -n quickpoll scale deploy/quickpoll-web --replicas=5` | 5 pods Running/Ready |
| TC-D06 | K8s self-healing | `kubectl -n quickpoll delete pod <web-pod>` | A new pod is created automatically, replicas back to desired count |
| TC-D07 | K8s load balancing | Refresh page several times | Footer "Served by" shows different pod names |
| TC-D08 | K8s DB persistence | Delete postgres pod | New pod starts with same data (PVC) |
| TC-D09 | Hybrid | Stop PostgreSQL on DB VM | `/healthz` returns 503, pods become NotReady; start DB → Ready again |
| TC-D10 | Hybrid | `kubectl -n quickpoll exec deploy/quickpoll-web -- python -c "import socket;socket.create_connection(('vm-postgres',5432))"` | Connection succeeds |
