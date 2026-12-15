# GUI (User Interface)

Server-rendered HTML (Flask + Jinja2 templates) with one CSS file — no JS framework, so the app stays lightweight
and the same image works on VM, Docker and Kubernetes.

| Template | Route | Who | Purpose |
|---|---|---|---|
| `login.html` | `/login` | everyone | Log in form |
| `register.html` | `/register` | everyone | Create account |
| `index.html` | `/` | everyone | List of active polls (Vote / Results / Delete for admin) |
| `vote.html` | `/poll/<id>` | logged-in users | Choose one option (radio buttons) |
| `results.html` | `/poll/<id>/results` | everyone | Aggregated results: count + % + bar per option, your vote in green |
| `create_poll.html` | `/admin/polls/new` | admin | Question + up to 5 options |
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
| Admin – create poll ![](screenshots/07_admin_create_poll.png) | |

## Navigation flow

```mermaid
flowchart LR
    A[Login] -->|valid| B[Polls list]
    A -->|no account| R[Register] --> A
    B -->|Vote| C[Vote page] -->|submit| D[Results]
    B -->|Results| D
    B -->|admin: + New poll| E[Create poll] --> B
    B -->|Log out| A
```
