#!/bin/bash
set -uo pipefail

DUMPS_DIR="${DUMPS_DIR:-/docker-entrypoint-initdb.d/dumps}"
DB_USER="${POSTGRES_USER:-postgres}"

restore_database() {
    local db="$1"
    local dump="$DUMPS_DIR/$db"

    if ! psql -v ON_ERROR_STOP=1 -U "$DB_USER" -d postgres \
        -tAc "SELECT 1 FROM pg_database WHERE datname = '$db'" | grep -q 1; then
        echo "[init-db] creando base de datos $db"
        createdb -U "$DB_USER" "$db"
    fi

    if [ ! -f "$dump" ]; then
        echo "[init-db] no se encontro el dump de $db, se omite"
        return
    fi

    echo "[init-db] restaurando $db desde $dump"
    if ! pg_restore -U "$DB_USER" -d "$db" \
        --no-owner --no-privileges "$dump"; then
        echo "[init-db] aviso: pg_restore reporto errores para $db"
    fi
}

for db in cvlacdb gruplacdb scopusdb; do
    restore_database "$db"
done
