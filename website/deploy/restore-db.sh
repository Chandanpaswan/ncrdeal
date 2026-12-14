#!/usr/bin/env bash
# Restore the database from a backup made by backup.sh. Takes a fresh backup first.
#   restore-db.sh /var/www/ncrdeal/backups/db/ncrdeal-<ts>-<kind>.dump
set -euo pipefail
DUMP=${1:?usage: restore-db.sh <dump file>}
[ -f "$DUMP" ] || { echo "not found: $DUMP"; exit 1; }
/var/www/ncrdeal/bin/backup.sh pre-deploy
sudo /bin/systemctl stop ncrdeal
pg_restore --clean --if-exists --no-owner -d ncrdeal "$DUMP"
sudo /bin/systemctl start ncrdeal
echo "restored $DUMP"
