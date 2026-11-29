#!/usr/bin/env bash
set -u
cd "$(dirname "$0")" || exit 1

echo "=============================================="
echo "              ScienLac - Inicio"
echo "=============================================="

pause_on_error() {
    if [ -t 0 ]; then
        read -r -p "Presione Enter para cerrar..." _
    fi
}

open_browser() {
    if [ "${SCIENLAC_NO_BROWSER:-0}" = "1" ]; then
        return
    fi
    if command -v xdg-open >/dev/null 2>&1; then
        xdg-open "http://localhost:5000" >/dev/null 2>&1 &
    elif command -v open >/dev/null 2>&1; then
        open "http://localhost:5000" >/dev/null 2>&1 &
    else
        echo "Abra manualmente esta direccion en su navegador:"
        echo "  http://localhost:5000"
    fi
}

if ! command -v docker >/dev/null 2>&1; then
    echo ""
    echo "Docker no esta instalado."
    echo "Instale Docker Desktop una sola vez desde:"
    echo "  https://www.docker.com/products/docker-desktop/"
    echo ""
    pause_on_error
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo ""
    echo "Docker esta instalado, pero no esta iniciado."
    echo "Abra Docker Desktop y espere a que indique que esta listo."
    echo "Luego vuelva a ejecutar este archivo."
    echo ""
    pause_on_error
    exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
    echo ""
    echo "Docker Compose no esta disponible."
    echo "Actualice Docker Desktop desde:"
    echo "  https://www.docker.com/products/docker-desktop/"
    echo ""
    pause_on_error
    exit 1
fi

echo ""
echo "Iniciando ScienLac..."
echo "La primera vez puede tardar varios minutos."
echo "Espere por favor; no cierre esta ventana."
echo ""

LOG_FILE="scienlac_inicio.log"
docker compose up -d --build --remove-orphans >"$LOG_FILE" 2>&1 &
COMPOSE_PID=$!
printf "Preparando"
while kill -0 "$COMPOSE_PID" 2>/dev/null; do
    printf "."
    sleep 5
done
printf "\n"
wait "$COMPOSE_PID"
COMPOSE_STATUS=$?

if [ "$COMPOSE_STATUS" -ne 0 ]; then
    echo ""
    echo "No se pudo iniciar ScienLac."
    echo "Verifique que Docker Desktop este abierto y que el puerto 5000 este libre."
    echo "Detalles tecnicos guardados en: $LOG_FILE"
    echo ""
    tail -n 20 "$LOG_FILE" 2>/dev/null
    echo ""
    pause_on_error
    exit 1
fi

echo ""
echo "Esperando a que la aplicacion termine de cargar..."
READY=0
for _ in $(seq 1 90); do
    if command -v curl >/dev/null 2>&1; then
        if curl -fsS "http://localhost:5000/health" >/dev/null 2>&1; then
            READY=1
            break
        fi
    else
        if docker compose ps --format '{{.Health}}' 2>/dev/null | grep -q "healthy"; then
            READY=1
            break
        fi
    fi
    sleep 2
done

echo ""
if [ "$READY" -eq 1 ]; then
    echo "=============================================="
    echo "          ScienLac esta listo"
    echo "=============================================="
    echo ""
    echo "Direccion: http://localhost:5000"
    echo ""
    echo "Para detenerlo, ejecute Detener_ScienLac."
    echo ""
    open_browser
else
    echo "La aplicacion no respondio a tiempo."
    echo "Abra Docker Desktop, espere unos segundos y vuelva a intentarlo."
    echo "Tambien puede revisar el estado con:"
    echo "  docker compose logs app"
    echo ""
    pause_on_error
    exit 1
fi
