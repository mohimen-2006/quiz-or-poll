# Deployment Guide — 4 Stages

```mermaid
flowchart TB
  subgraph S1[Stage 1 · VM]
    U1[Browser] --> N[Nginx :80] --> G[Gunicorn :8000<br/>Flask app] --> P1[(PostgreSQL<br/>same VM)]
  end
  subgraph S2[Stage 2 · Docker]
    U2[Browser :8080] --> W[quiz-web container] -- quiznet --> D[(quiz-db container)] --- V[(volume pgdata)]
  end
  subgraph S3[Stage 3 · Kubernetes / Minikube]
    U3[Browser :30080] --> SVC[Service NodePort] --> R1[pod] & R2[pod] & R3[pod] --> PG[(postgres pod + PVC)]
  end
  subgraph S4[Stage 4 · Hybrid]
    U4[Browser] --> K[3 web pods in Minikube] --> E[Service vm-postgres<br/>+ EndpointSlice] --> VM[(PostgreSQL on<br/>VirtualBox VM)]
  end
```

---

## Stage 0 — Run locally (quick check)
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python wsgi.py                 # http://localhost:5000  (uses SQLite)
python -m pytest -v            # run all 40 tests
```

---

## Stage 1 — Ubuntu VM (VirtualBox + Nginx)

1. **Create the VM** in VirtualBox: Ubuntu Server 22.04/24.04, 2 GB RAM, 2 CPU, 15 GB disk.
   - Network → Adapter 1: **NAT** (internet), Adapter 2: **Host-only Adapter** (so your PC can reach it, e.g. `192.168.56.x`).
2. Copy the project into the VM (`git clone …` or `scp -r quiz-poll-app user@192.168.56.x:~`).
3. Run the installer:
   ```bash
   cd quiz-poll-app
   sudo bash deploy/vm/setup_app_vm.sh
   ```
   It installs Python, PostgreSQL, Nginx, creates a virtualenv in `/opt/quizapp`, a **systemd** service (gunicorn on 127.0.0.1:8000) and an **Nginx** reverse proxy on port 80.
4. Open `http://<vm-host-only-ip>/` from your PC → log in as `admin / admin123`.
5. Checks:
   ```bash
   systemctl status quizapp nginx postgresql
   curl http://127.0.0.1/healthz
   journalctl -u quizapp -f          # app logs
   ```

---

## Stage 2 — Docker (shared network + persistent volume)
```bash
docker compose up -d --build
docker compose ps
open http://localhost:8080
```
- **Shared network:** `quiznet` (bridge). The app reaches the DB using the service name `db` as hostname.
- **Persistent volume:** `pgdata` → `/var/lib/postgresql/data`.
- Persistence test: vote → `docker compose down` → `docker compose up -d` → vote is still there.
  (`docker compose down -v` deletes the volume too.)
- Useful: `docker compose logs -f web`, `docker network inspect quiz-poll-app_quiznet`, `docker volume ls`.

---

## Stage 3 — Kubernetes on Minikube (replicas, scaling, self-healing)
```bash
minikube start --cpus=2 --memory=4096
eval $(minikube docker-env)              # Windows PowerShell: minikube docker-env | Invoke-Expression
docker build -t quickpoll:1.2 .          # build the image INSIDE minikube

kubectl apply -f k8s/00-namespace.yaml
kubectl apply -f k8s/01-config.yaml
kubectl apply -f k8s/02-postgres.yaml
kubectl apply -f k8s/03-app.yaml
kubectl -n quickpoll get pods -w          # wait for 3 web pods + 1 postgres pod Ready

minikube service quickpoll-web -n quickpoll --url     # or http://$(minikube ip):30080
```

**Scaling**
```bash
kubectl -n quickpoll scale deployment quickpoll-web --replicas=5
kubectl -n quickpoll get pods
# optional autoscaling
minikube addons enable metrics-server
kubectl apply -f k8s/04-hpa.yaml
kubectl -n quickpoll get hpa
```

**Self-healing**
```bash
kubectl -n quickpoll get pods
kubectl -n quickpoll delete pod <one-quickpoll-web-pod>
kubectl -n quickpoll get pods -w     # a replacement pod is created immediately
```
Liveness/readiness probes call `/healthz`; a hung container is restarted, and a pod that can't reach the DB stops receiving traffic.

**Load balancing:** refresh the page — the footer "Served by …" changes between pod names.

---

## Stage 4 — Hybrid (app on Kubernetes, DB on a VM)

1. **DB VM:** create a second Ubuntu VM in VirtualBox with a **Host-only adapter** on the same network Minikube can reach.
   - Easiest: start Minikube with the VirtualBox driver — `minikube start --driver=virtualbox` — then Minikube and the DB VM share the VirtualBox host-only network.
   - With the Docker driver it also works as long as your PC can ping the VM IP (traffic is NATed through the host).
   ```bash
   # inside the DB VM
   sudo DB_PASSWORD=quizpass ALLOWED_NET=192.168.56.0/24 bash setup_db_vm.sh
   ip -4 addr        # note the host-only IP, e.g. 192.168.56.10
   ```
   (Use the subnet of your host-only network; with the virtualbox driver check `minikube ip`.)
2. **Point Kubernetes at the VM:** edit `k8s/hybrid/external-db.yaml` and put the VM IP in `addresses`.
3. Apply:
   ```bash
   kubectl -n quickpoll delete -f k8s/02-postgres.yaml          # remove the in-cluster DB
   kubectl apply -f k8s/hybrid/external-db.yaml                  # Service + EndpointSlice + new ConfigMap
   kubectl -n quickpoll rollout restart deployment quickpoll-web
   kubectl -n quickpoll get pods -w
   ```
4. Verify:
   ```bash
   kubectl -n quickpoll exec deploy/quickpoll-web -- python -c "import socket;socket.create_connection(('vm-postgres',5432));print('DB reachable')"
   # on the DB VM: the tables now exist
   sudo -u postgres psql -d quizdb -c "\dt"
   ```

### Troubleshooting
| Symptom | Fix |
|---|---|
| Pods `ErrImageNeverPull` / `ImagePullBackOff` | You built the image outside Minikube → run `eval $(minikube docker-env)` and rebuild |
| Pods Running but not Ready | `/healthz` failing → DB unreachable: `kubectl -n quickpoll logs deploy/quickpoll-web` |
| Hybrid: connection timed out | VM firewall (`sudo ufw status`), `listen_addresses='*'`, `pg_hba.conf` subnet, wrong IP |
| Hybrid: password authentication failed | Secret `DB_USER/DB_PASSWORD` must match what you created on the VM |
| Nginx 502 Bad Gateway (VM) | `systemctl status quizapp` / `journalctl -u quizapp` |

---

## Upgrading v1.0 → v1.1 (Quiz mode)

Only the application code changed. On start, the app adds the two new columns
(`polls.kind`, `options.is_correct`) to an existing database by itself and seeds 2 sample quizzes,
so **old users, polls and votes are kept**.

| Stage | Command |
|---|---|
| VM | `sudo cp -r app /opt/quizapp/ && sudo chown -R quizapp:quizapp /opt/quizapp && sudo systemctl restart quizapp` |
| Docker | `sudo docker compose up -d --build` |
| Kubernetes | `eval $(minikube docker-env) && docker build -t quickpoll:1.1 . && kubectl apply -f k8s/03-app.yaml` |

Check: `curl http://127.0.0.1/healthz` (VM) → `"status":"ok"`, and the home page shows **QUIZ** tags.

---

## Upgrading v1.1 → v1.2 (new pages + more questions)

Only the application code changed. On start the app creates one small new table (`seed_batches`)
and adds the 10 new polls and 14 new quizzes **once** — old users, polls and votes are kept,
and questions you delete later are not added back.

| Stage | Command |
|---|---|
| VM (VMware / VirtualBox) | `sudo cp -r app /opt/quizapp/ && sudo chown -R quizapp:quizapp /opt/quizapp && sudo systemctl restart quizapp` |
| Docker | `sudo docker compose up -d --build` |
| Kubernetes | `eval $(minikube docker-env) && docker build -t quickpoll:1.2 . && kubectl apply -f k8s/03-app.yaml` |

Fresh VM install: same as Stage 1 — `sudo bash deploy/vm/setup_app_vm.sh`.
Check: open `http://<vm-ip>/quizzes` → "16 quizzes", `http://<vm-ip>/polls` → "12 polls".
