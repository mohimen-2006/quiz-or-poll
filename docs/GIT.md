# Git — Version Control

The project ships as a Git repository (the `.git` folder is inside the zip). Check the history with:
```bash
git log --oneline --graph --all
```

## 1. Push it to GitHub
```bash
cd quiz-poll-app
git remote add origin https://github.com/<your-username>/quickpoll.git
git branch -M main
git push -u origin main
git push origin --all      # push the feature branches too
git push origin --tags
```

## 2. Branching strategy (feature branches)
```
main ────●────────●──────────●──────────●──────────● (v1.0)
          \      /  \       /  \       /  \       /
feature/   app ─●    docker ●   k8s ───●   hybrid ●
```
| Branch | Content |
|---|---|
| `main` | Stable code, every merge is tested |
| `feature/app-core` | Flask app, models, GUI, tests |
| `feature/vm-deploy` | Nginx + systemd + VM scripts |
| `feature/docker` | Dockerfile + docker-compose |
| `feature/kubernetes` | Minikube manifests |
| `feature/hybrid` | External DB VM + EndpointSlice |

## 3. Commit message convention
`<type>: <short description>` — types: `feat`, `fix`, `docs`, `test`, `ci`, `chore`.
Examples: `feat: add one-vote-per-user constraint`, `test: add login test cases`.

## 4. Typical workflow
```bash
git checkout main && git pull
git checkout -b feature/my-change
# ...edit...
python -m pytest -q              # tests must pass before committing
git add .
git commit -m "feat: my change"
git push -u origin feature/my-change
# open a Pull Request -> review -> merge into main
```

## 5. What is NOT committed (`.gitignore`)
`venv/`, `__pycache__/`, `*.db` (local SQLite), `.env` (secrets), IDE folders.

## 6. Tags
`v1.0` marks the version with all 4 deployment stages complete:
```bash
git tag -a v1.0 -m "All deployment stages"
git checkout v1.0
```

## 7. Useful commands
| Command | Use |
|---|---|
| `git status` | What changed |
| `git diff` | Show line changes |
| `git log --oneline --graph` | History |
| `git checkout -- <file>` | Discard local edits to a file |
| `git revert <commit>` | Undo a commit safely (new commit) |
| `git stash` / `git stash pop` | Park unfinished work |
