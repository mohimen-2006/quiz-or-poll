#!/usr/bin/env bash
# Stage 4 (Hybrid) - PostgreSQL on its own Ubuntu VM, reachable from Minikube.
# Usage (inside the DB VM):  sudo bash setup_db_vm.sh
# VirtualBox networking: give the VM a "Host-only Adapter" (e.g. 192.168.56.10)
# so both your host (Minikube) and the VM can reach each other.
set -euo pipefail

DB_NAME=${DB_NAME:-quizdb}
DB_USER=${DB_USER:-quizuser}
DB_PASSWORD=${DB_PASSWORD:-quizpass}
ALLOWED_NET=${ALLOWED_NET:-0.0.0.0/0}   # tighten to your host-only subnet, e.g. 192.168.56.0/24

apt-get update -y
apt-get install -y postgresql ufw
systemctl enable --now postgresql

PG_VER=$(ls /etc/postgresql | sort -V | tail -1)
PG_CONF=/etc/postgresql/${PG_VER}/main

echo "==> Create user/db"
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};"

echo "==> Listen on all interfaces"
sed -i "s/^#\?listen_addresses.*/listen_addresses = '*'/" ${PG_CONF}/postgresql.conf
grep -q "quizapp-hybrid" ${PG_CONF}/pg_hba.conf || \
  echo "host  ${DB_NAME}  ${DB_USER}  ${ALLOWED_NET}  scram-sha-256  # quizapp-hybrid" >> ${PG_CONF}/pg_hba.conf
systemctl restart postgresql

echo "==> Firewall"
ufw allow OpenSSH
ufw allow 5432/tcp
ufw --force enable

echo "==> DB VM ready on: $(hostname -I)"
echo "    Put this IP in k8s/hybrid/external-db.yaml"
