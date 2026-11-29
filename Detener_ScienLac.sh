#!/usr/bin/env bash
set -u
cd "$(dirname "$0")" || exit 1

echo "=============================================="
echo "              ScienLac - Detener"
echo "=============================================="

if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
    echo "Docker no esta disponible. Abra Docker Desktop e intente de nuevo."
    exit 1
fi

docker compose down
echo ""
echo "ScienLac se detuvo correctamente."
echo "Los datos y los resultados se conservan para la proxima vez."
if [ -t 0 ]; then
    read -r -p "Presione Enter para cerrar..." _
fi
