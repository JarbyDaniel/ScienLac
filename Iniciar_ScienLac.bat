@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title ScienLac - Inicio

echo ==============================================
echo               ScienLac - Inicio
echo ==============================================
echo.

where docker >nul 2>nul
if errorlevel 1 (
    echo Docker no esta instalado.
    echo.
    echo Instale Docker Desktop una sola vez desde:
    echo   https://www.docker.com/products/docker-desktop/
    echo.
    start "" "https://www.docker.com/products/docker-desktop/"
    pause
    exit /b 1
)

docker info >nul 2>nul
if errorlevel 1 (
    echo Docker esta instalado, pero no esta iniciado.
    echo Abra Docker Desktop y espere a que indique que esta listo.
    echo Luego vuelva a ejecutar este archivo.
    echo.
    pause
    exit /b 1
)

docker compose version >nul 2>nul
if errorlevel 1 (
    echo Docker Compose no esta disponible.
    echo Actualice Docker Desktop desde:
    echo   https://www.docker.com/products/docker-desktop/
    echo.
    pause
    exit /b 1
)

set "LOG=scienlac_inicio.log"
echo Iniciando ScienLac...
echo La primera vez puede tardar varios minutos.
echo Espere por favor; puede ver el progreso en Docker Desktop.
echo.

docker compose up -d --build --remove-orphans > "%LOG%" 2>&1
if errorlevel 1 (
    echo.
    echo No se pudo iniciar ScienLac.
    echo Verifique que Docker Desktop este abierto y que el puerto 5000 este libre.
    echo Detalles tecnicos guardados en: %LOG%
    echo.
    powershell -NoProfile -Command "Get-Content -Path '%LOG%' -Tail 20" 2>nul
    echo.
    pause
    exit /b 1
)

echo.
echo Esperando a que la aplicacion termine de cargar...
set READY=0
for /l %%i in (1,1,90) do (
    powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://localhost:5000/health; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>nul
    if not errorlevel 1 (
        set READY=1
        goto :ready
    )
    timeout /t 2 /nobreak >nul
)

:ready
echo.
if "%READY%"=="1" (
    echo ==============================================
    echo           ScienLac esta listo
    echo ==============================================
    echo.
    echo Direccion: http://localhost:5000
    echo.
    echo Para detenerlo, ejecute Detener_ScienLac.bat
    echo.
    start "" "http://localhost:5000"
) else (
    echo La aplicacion no respondio a tiempo.
    echo Abra Docker Desktop, espere unos segundos y vuelva a intentarlo.
    echo.
    echo Tambien puede revisar el estado con:
    echo   docker compose logs app
)
echo.
pause
endlocal
