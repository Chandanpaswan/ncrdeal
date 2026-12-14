#!/usr/bin/env bash
# Deploy one NCR Deal release from a source tarball (made with `git archive` or tar).
# Runs on the VPS as the `ncrdeal` user:   /var/www/ncrdeal/bin/deploy.sh /tmp/ncrdeal-<sha>.tar.gz [label]
#
# Layout:  /var/www/ncrdeal/
#            releases/<timestamp>-<label>/   one folder per release, each with its own venv
#            current -> releases/...         what gunicorn serves
#            shared/.env  shared/media/      kept across releases
#            backups/                        database + media backups
# If the health check fails after the switch, the previous release is put back automatically.
set -euo pipefail

APP=/var/www/ncrdeal
TARBALL=${1:?usage: deploy.sh <tarball> [label]}
LABEL=${2:-manual}
KEEP=5
TS=$(date +%Y%m%d%H%M%S)
REL="$APP/releases/$TS-$LABEL"
PREV=$(readlink -f "$APP/current" 2>/dev/null || true)

log() { echo "[deploy $(date +%T)] $*"; }

log "unpacking to $REL"
mkdir -p "$REL"
tar -xzf "$TARBALL" -C "$REL"
# accept tarballs rooted at the repo (website/ inside) or at the Django project
if [ ! -f "$REL/manage.py" ] && [ -f "$REL/website/manage.py" ]; then
  shopt -s dotglob; mv "$REL/website"/* "$REL"/; rmdir "$REL/website"; shopt -u dotglob
fi
[ -f "$REL/manage.py" ] || { log "manage.py not found in tarball"; rm -rf "$REL"; exit 1; }
rm -rf "$REL/media" "$REL/db.sqlite3" "$REL/.env"
ln -s "$APP/shared/.env" "$REL/.env"
ln -s "$APP/shared/media" "$REL/media"

log "virtualenv + requirements"
python3 -m venv "$REL/.venv"
"$REL/.venv/bin/pip" install -q --upgrade pip wheel
"$REL/.venv/bin/pip" install -q -r "$REL/requirements/prod.txt"

M="$REL/.venv/bin/python $REL/manage.py"
export DJANGO_SETTINGS_MODULE=config.settings.prod
log "django checks"
$M check --deploy --fail-level ERROR

log "database backup before migrating"
"$APP/bin/backup.sh" pre-deploy

log "migrate + collectstatic"
$M migrate --noinput
$M collectstatic --noinput -v 0

log "switching current -> $REL"
ln -sfn "$REL" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
sudo /bin/systemctl restart ncrdeal

healthy() {
  for _ in $(seq 1 20); do
    code=$(curl -s -o /dev/null -w '%{http_code}' --unix-socket /run/ncrdeal/gunicorn.sock \
           -H 'Host: ncrdeal.com' -H 'X-Forwarded-Proto: https' http://localhost/health/ || true)
    [ "$code" = 200 ] && return 0
    sleep 1
  done
  return 1
}

if healthy; then
  log "healthy: $REL"
else
  log "HEALTH CHECK FAILED"
  if [ -n "$PREV" ] && [ -d "$PREV" ]; then
    log "rolling back to $PREV (code only; restore the pre-deploy DB backup by hand if a migration was the cause)"
    ln -sfn "$PREV" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
    sudo /bin/systemctl restart ncrdeal
  fi
  exit 1
fi

log "pruning old releases (keeping $KEEP)"
ls -1dt "$APP"/releases/*/ | tail -n +$((KEEP + 1)) | while read -r old; do
  [ "$(readlink -f "$old")" = "$(readlink -f "$APP/current")" ] || rm -rf "$old"
done
rm -f "$TARBALL"
log "done"
