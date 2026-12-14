#!/usr/bin/env bash
# Point `current` back at an earlier release and restart.
#   rollback.sh            -> the release before the current one
#   rollback.sh <folder>   -> a specific folder name from /var/www/ncrdeal/releases
# Code only. Database: restore a file from /var/www/ncrdeal/backups/db/ with restore-db.sh if needed.
set -euo pipefail
APP=/var/www/ncrdeal
CUR=$(readlink -f "$APP/current")
if [ -n "${1:-}" ]; then
  TARGET="$APP/releases/$1"
else
  TARGET=$(ls -1dt "$APP"/releases/*/ | sed 's:/$::' | grep -vx "$CUR" | head -1)
fi
[ -d "$TARGET" ] || { echo "no such release: $TARGET"; ls -1t "$APP/releases"; exit 1; }
echo "rolling back: $CUR -> $TARGET"
ln -sfn "$TARGET" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
sudo /bin/systemctl restart ncrdeal
sleep 2
curl -s -o /dev/null -w 'health %{http_code}\n' --unix-socket /run/ncrdeal/gunicorn.sock \
     -H 'Host: ncrdeal.com' -H 'X-Forwarded-Proto: https' http://localhost/health/
