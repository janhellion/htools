#!/bin/bash
# SURE PostgreSQL daily backup
# Runs via cron - dumps sure_production DB to /mnt/HAVAMAL/00_BAKS/sure/

BACKUP_DIR=/mnt/HAVAMAL/00_BAKS/sure
RETENTION_DAYS=30
TIMESTAMP=$(date +'%Y%m%d_%H%M%S')
FILENAME=sure_production_${TIMESTAMP}.sql.gz

mkdir -p "$BACKUP_DIR"

docker exec sure-db pg_dump -U sure_user -d sure_production --no-owner 2>/dev/null | gzip > "$BACKUP_DIR/$FILENAME"

# Check success
if [ ${PIPESTATUS[0]} -eq 0 ]; then
    echo "OK: $FILENAME ($(du -h "$BACKUP_DIR/$FILENAME" | cut -f1))"
    
    # Clean old backups
    find "$BACKUP_DIR" -name 'sure_production_*.sql.gz' -mtime +$RETENTION_DAYS -delete
else
    echo "FAILED: pg_dump error"
    rm -f "$BACKUP_DIR/$FILENAME"
    exit 1
fi
