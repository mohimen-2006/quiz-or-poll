#!/usr/bin/env bash
# Stage 1 - install QuickPoll on an Ubuntu VM (VirtualBox) behind Nginx.
# Usage (inside the VM, from the project folder):  sudo bash deploy/vm/setup_app_vm.sh
# Set USE_LOCAL_PG=0 and DB_HOST=<ip> to point at a DB on another machine.
set -euo pipefail

APP_DIR=/opt/quizapp
APP_USER=quizapp
USE_LOCAL_PG=${USE_LOCAL_PG:-1}
DB_HOST=${DB_HOST:-127.0.0.1}
DB_NAME=${DB_NAME:-quizdb}
DB_USER=${DB_USER:-quizuser}
DB_PASSWORD=${DB_PASSWORD:-quizpass}

echo "==> Installing packages"
apt-get update -y
apt-get install -y python3 python3-venv python3-pip nginx
if [ "$USE_LOCAL_PG" = "1" ]; then
  apt-get install -y postgresql
  systemctl enable --now postgresql
  sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';"
  sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1 || \
    sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};"
fi

echo "==> Copying app to ${APP_DIR}"
id -u $APP_USER &>/dev/null || useradd --system --home $APP_DIR --shell /usr/sbin/nologin $APP_USER
mkdir -p $APP_DIR
cp -r app wsgi.py requirements.txt $APP_DIR/
python3 -m venv $APP_DIR/venv
$APP_DIR/venv/bin/pip install --upgrade pip
$APP_DIR/venv/bin/pip install -r $APP_DIR/requirements.txt

cat > $APP_DIR/.env <<EOF
DB_HOST=${DB_HOST}
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
SECRET_KEY=$(openssl rand -hex 24)
EOF
chmod 600 $APP_DIR/.env
chown -R $APP_USER:$APP_USER $APP_DIR

echo "==> systemd service (gunicorn)"
cp deploy/vm/quizapp.service /etc/systemd/system/quizapp.service
systemctl daemon-reload
systemctl enable --now quizapp

echo "==> Nginx reverse proxy"
cp deploy/vm/nginx-quizapp.conf /etc/nginx/sites-available/quizapp
ln -sf /etc/nginx/sites-available/quizapp /etc/nginx/sites-enabled/quizapp
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo "==> Done. Open http://$(hostname -I | awk '{print $1}')/  (admin / admin123)"
curl -s http://127.0.0.1/healthz || true
