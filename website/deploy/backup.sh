#!/usr/bin/env bash
# Back up the NCR Deal PostgreSQL database and uploaded media.
#   backup.sh            nightly (cron): database + media, keeps 14 days
#   backup.sh pre-deploy database only, called by deploy.sh before migrations
set -euo pipefail
APP=/var/www/ncrdeal
DB=ncrdeal
KIND=${1:-nightly}
TS=$(date +%Y%m%d-%H%M%S)
mkdir -p "$APP/backups/db" "$APP/backups/media"
umask 077

pg_dump -Fc "$DB" > "$APP/backups/db/$DB-$TS-$KIND.dump"
echo "db backup: $APP/backups/db/$DB-$TS-$KIND.dump"

if [ "$KIND" = nightly ]; then
  tar -czf "$APP/backups/media/media-$TS.tar.gz" -C "$APP/shared" media
  echo "media backup: $APP/backups/media/media-$TS.tar.gz"
  find "$APP/backups/db" "$APP/backups/media" -type f -mtime +14 -delete
fi
# keep only the 10 newest pre-deploy dumps
ls -1t "$APP"/backups/db/*-pre-deploy.dump 2>/dev/null | tail -n +11 | xargs -r rm -f
