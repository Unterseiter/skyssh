#!/bin/sh
# skyssh backup:
#   1) дамп БД WordPress (mysqldump)      -> Яндекс.Диск (WebDAV)
#   2) дамп SQLite + архив конфигов        -> Dropbox (upload API)
# Скрипт не падает: любая ошибка логируется, следующий шаг выполняется.

set -u

TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
TMP_DIR="/tmp/backup_$TIMESTAMP"
mkdir -p "$TMP_DIR/configs"

log() { echo "[backup $(date '+%Y-%m-%d %H:%M:%S')] $*"; }

# ---------- 1. WordPress DB -> Яндекс.Диск ----------
DB_HOST="${WORDPRESS_DB_HOST:-wordpress-db}"
DB_NAME="${WORDPRESS_DB_NAME:-wordpress}"
DB_USER="${WORDPRESS_DB_USER:-wordpress}"
export MYSQL_PWD="${WORDPRESS_DB_PASSWORD:-wordpress}"

DUMP_RAW="$TMP_DIR/wordpress_$TIMESTAMP.sql"
DUMP_GZ="$DUMP_RAW.gz"

log "Создаю дамп MySQL: $DB_NAME@$DB_HOST"
if mysqldump -h "$DB_HOST" -u "$DB_USER" --single-transaction --quick "$DB_NAME" > "$DUMP_RAW" 2>"$TMP_DIR/mysqldump.err"; then
    gzip "$DUMP_RAW"
    log "Дамп создан: $(du -h "$DUMP_GZ" | cut -f1)"

    if [ -n "${YANDEX_TOKEN:-}" ]; then
        log "Загружаю дамп на Яндекс.Диск..."
        # WebDAV не создаёт папки сам — сначала MKCOL (409 = уже есть, ок)
        curl -s -o /dev/null -X MKCOL -H "Authorization: OAuth $YANDEX_TOKEN" \
            "https://webdav.yandex.ru/backups/"
        HTTP=$(curl -s -o /dev/null -w "%{http_code}" -T "$DUMP_GZ" \
            -H "Authorization: OAuth $YANDEX_TOKEN" \
            "https://webdav.yandex.ru/backups/wordpress_$TIMESTAMP.sql.gz")
        case "$HTTP" in
            201|204) log "Яндекс.Диск: загружено (HTTP $HTTP)" ;;
            *)       log "ОШИБКА: Яндекс.Диск вернул HTTP $HTTP" ;;
        esac
    else
        log "YANDEX_TOKEN не задан — загрузка на Яндекс.Диск пропущена"
    fi
else
    log "ОШИБКА: mysqldump: $(cat "$TMP_DIR/mysqldump.err")"
fi

# ---------- 2. SQLite + конфиги -> Dropbox ----------
SQLITE_DUMP="$TMP_DIR/weather_$TIMESTAMP.db"
ARCHIVE="$TMP_DIR/skyssh_$TIMESTAMP.tar.gz"

if [ -f /data/weather.db ]; then
    log "Создаю дамп SQLite..."
    if sqlite3 /data/weather.db ".backup '$SQLITE_DUMP'"; then
        cp /configs/docker-compose.yml /configs/.env "$TMP_DIR/configs/" 2>/dev/null || true
        tar czf "$ARCHIVE" -C "$TMP_DIR" "weather_$TIMESTAMP.db" configs
        log "Архив создан: $(du -h "$ARCHIVE" | cut -f1)"

        if [ -n "${DROPBOX_TOKEN:-}" ]; then
            log "Загружаю архив в Dropbox..."
            HTTP=$(curl -s -o /dev/null -w "%{http_code}" -X POST \
                "https://content.dropboxapi.com/2/files/upload" \
                -H "Authorization: Bearer $DROPBOX_TOKEN" \
                -H "Dropbox-API-Arg: {\"path\": \"/backups/skyssh_$TIMESTAMP.tar.gz\", \"mode\": \"add\", \"autorename\": true}" \
                -H "Content-Type: application/octet-stream" \
                --data-binary @"$ARCHIVE")
            if [ "$HTTP" = "200" ]; then
                log "Dropbox: загружено (HTTP 200)"
            else
                log "ОШИБКА: Dropbox вернул HTTP $HTTP"
            fi
        else
            log "DROPBOX_TOKEN не задан — загрузка в Dropbox пропущена"
        fi
    else
        log "ОШИБКА: sqlite3 backup не удался"
    fi
else
    log "/data/weather.db не найден — пропускаю бэкап SQLite"
fi

rm -rf "$TMP_DIR"
log "Готово."
exit 0
