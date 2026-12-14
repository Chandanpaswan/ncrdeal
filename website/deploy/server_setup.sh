#!/usr/bin/env bash
# One-time (idempotent) server preparation for NCR Deal on Ubuntu 24.04. Run as root:
#   bash server_setup.sh /tmp/ncrdeal-deploy        (folder holding this deploy/ kit)
# It never edits or removes other sites: it only ADDS ncrdeal files, and backs up /etc/nginx first.
# Options (env):  ENABLE_UFW=1  turn ufw on (only after checking which ports other sites need)
#                 USE_REDIS=1   install/use local redis for the cache
set -euo pipefail
KIT=${1:?usage: server_setup.sh <deploy kit dir>}
APP=/var/www/ncrdeal
TS=$(date +%Y%m%d-%H%M%S)
log() { echo "[setup] $*"; }

log "backing up /etc/nginx -> /root/backups/nginx-$TS.tar.gz"
mkdir -p /root/backups
tar -czf "/root/backups/nginx-$TS.tar.gz" -C /etc nginx 2>/dev/null || true

log "packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
PKGS="python3 python3-venv python3-dev build-essential libpq-dev postgresql postgresql-contrib nginx certbot python3-certbot-nginx curl ufw fail2ban"
[ "${USE_REDIS:-0}" = 1 ] && PKGS="$PKGS redis-server"
apt-get install -y -q $PKGS

log "user + folders"
id ncrdeal >/dev/null 2>&1 || useradd --system --create-home --home-dir /home/ncrdeal --shell /bin/bash ncrdeal
usermod -aG ncrdeal www-data            # nginx reads the gunicorn socket
mkdir -p "$APP"/{releases,shared/media,backups/db,backups/media,bin}
install -m 755 "$KIT"/deploy.sh "$KIT"/rollback.sh "$KIT"/backup.sh "$KIT"/restore-db.sh "$APP/bin/"
chown -R ncrdeal:ncrdeal "$APP"
chmod 755 "$APP" "$APP/releases" "$APP/shared"
chmod 700 "$APP/backups"

log "postgresql database + role (existing databases are left alone)"
DBPASS_FILE=/root/.ncrdeal-dbpass
[ -f "$DBPASS_FILE" ] || (umask 077; openssl rand -hex 24 > "$DBPASS_FILE")
DBPASS=$(cat "$DBPASS_FILE")
sudo -u postgres psql -qtAc "SELECT 1 FROM pg_roles WHERE rolname='ncrdeal'" | grep -q 1 \
  || sudo -u postgres psql -qc "CREATE ROLE ncrdeal LOGIN PASSWORD '$DBPASS'"
sudo -u postgres psql -qtAc "SELECT 1 FROM pg_database WHERE datname='ncrdeal'" | grep -q 1 \
  || sudo -u postgres createdb -O ncrdeal -E UTF8 ncrdeal
# pg_dump in backup.sh uses peer auth over the local socket as the ncrdeal user

log "production .env (created once; existing file is kept)"
if [ ! -f "$APP/shared/.env" ]; then
  REDIS_LINE="# REDIS_URL="
  [ "${USE_REDIS:-0}" = 1 ] && REDIS_LINE="REDIS_URL=redis://127.0.0.1:6379/5"
  (umask 077; cat > "$APP/shared/.env" <<ENV
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY=$(openssl rand -base64 48 | tr -d '\n/+=')
DEBUG=False
ALLOWED_HOSTS=ncrdeal.com,www.ncrdeal.com
SITE_URL=https://ncrdeal.com
DATABASE_URL=postgres://ncrdeal:$DBPASS@127.0.0.1:5432/ncrdeal
$REDIS_LINE
MEDIA_ROOT=$APP/shared/media
ADMIN_URL=ncr-backoffice/
ADMIN_NOTIFY_EMAIL=leads@ncrdeal.com
SMS_BACKEND=console
# EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
# EMAIL_HOST=
# EMAIL_HOST_USER=
# EMAIL_HOST_PASSWORD=
ENV
  )
  chown ncrdeal:ncrdeal "$APP/shared/.env"
fi

log "sudo rule: ncrdeal may only restart/stop/start its own service"
cat > /etc/sudoers.d/ncrdeal <<'SUDO'
ncrdeal ALL=(root) NOPASSWD: /bin/systemctl restart ncrdeal, /bin/systemctl start ncrdeal, /bin/systemctl stop ncrdeal, /bin/systemctl status ncrdeal
SUDO
chmod 440 /etc/sudoers.d/ncrdeal
visudo -cf /etc/sudoers.d/ncrdeal

log "systemd unit"
install -m 644 "$KIT/systemd/ncrdeal.service" /etc/systemd/system/ncrdeal.service
systemctl daemon-reload
systemctl enable ncrdeal >/dev/null 2>&1 || true

log "nginx site (new file only)"
if [ ! -f /etc/nginx/sites-available/ncrdeal.conf ]; then
  install -m 644 "$KIT/nginx/ncrdeal.conf" /etc/nginx/sites-available/ncrdeal.conf
fi
ln -sfn /etc/nginx/sites-available/ncrdeal.conf /etc/nginx/sites-enabled/ncrdeal.conf
mkdir -p /var/www/html
nginx -t && systemctl reload nginx

log "nightly backup at 02:30"
cat > /etc/cron.d/ncrdeal-backup <<'CRON'
30 2 * * * ncrdeal /var/www/ncrdeal/bin/backup.sh nightly >> /var/www/ncrdeal/backups/backup.log 2>&1
CRON
chmod 644 /etc/cron.d/ncrdeal-backup

log "fail2ban (sshd jail)"
if [ ! -f /etc/fail2ban/jail.d/ncrdeal-sshd.local ] && [ ! -f /etc/fail2ban/jail.local ]; then
  printf '[sshd]\nenabled = true\nmaxretry = 5\nbantime = 1h\n' > /etc/fail2ban/jail.d/ncrdeal-sshd.local
fi
systemctl enable --now fail2ban >/dev/null 2>&1 || true

log "firewall rules"
ufw allow OpenSSH >/dev/null
ufw allow 'Nginx Full' >/dev/null
if [ "${ENABLE_UFW:-0}" = 1 ]; then ufw --force enable; fi
ufw status | head -20

log "setup finished"
