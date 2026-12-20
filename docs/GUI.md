# GUI (User Interface)

Server-rendered HTML (Flask + Jinja2 templates) with one CSS file — no JS framework, so the app stays lightweight
and the same image works on VM, Docker and Kubernetes.

| Template | Route | Who | Purpose |
|---|---|---|---|
| `login.html` | `/login` | everyone | Log in form |
| `register.html` | `/register` | everyone | Create account |
| `index.html` | `/` | everyone | Polls & quizzes with POLL / QUIZ tags, personal **quiz score** |
| `vote.html` | `/poll/<id>` | logged-in users | Choose one option (radio buttons) |
| `results.html` | `/poll/<id>/results` | everyone | Aggregated results: count + % + bar. Quiz: % answered correctly, correct answer in green, your wrong answer in red (key hidden until you answer) |
| `create_poll.html` | `/admin/polls/new` | admin | Choose **Poll or Quiz**, question, up to 5 options, tick the correct one for a quiz |
| `base.html` | — | — | Shared layout: top bar, flash messages, footer |

**Design notes**
- Flash messages: green = success, red = error, blue = info.
- The footer shows **"Served by &lt;hostname&gt;"** — on Kubernetes this is the pod name, so you can *see* load balancing between replicas.
- Responsive grid: poll cards wrap on small screens.

## Screenshots

| | |
|---|---|
| Login ![](screenshots/01_login.png) | Login error ![](screenshots/02_login_error.png) |
| Register ![](screenshots/03_register.png) | Polls list ![](screenshots/04_polls_list.png) |
| Vote ![](screenshots/05_vote.png) | Results ![](screenshots/06_results.png) |
| Admin – create poll / quiz ![](screenshots/07_admin_create_poll.png) | Quiz question ![](screenshots/08_quiz_answer.png) |
| Quiz – wrong answer ![](screenshots/09_quiz_wrong.png) | Quiz – correct answer ![](screenshots/10_quiz_correct.png) |
| Polls page (v1.2) ![](screenshots/11_polls_page.png) | Quizzes page (v1.2) ![](screenshots/12_quizzes_page.png) |
| Leaderboard (v1.2) ![](screenshots/13_leaderboard.png) | My answers (v1.2) ![](screenshots/14_my_answers.png) |
| Next quiz button (v1.2) ![](screenshots/15_next_quiz.png) | |

## Navigation flow

```mermaid
flowchart LR
    A[Login] -->|valid| B[Polls list]
    A -->|no account| R[Register] --> A
    B -->|Vote| C[Vote page] -->|submit| D[Results]
    B -->|Results| D
    B -->|admin: + New poll| E[Create poll] --> B
    B -->|Log out| A
    B --> P[Polls page] -->|Vote on next poll| C
    B --> Q[Quizzes page] -->|Start / Continue quiz| C
    D -->|Next quiz| C
    B --> L[Leaderboard]
    B --> M[My answers] --> D
```
