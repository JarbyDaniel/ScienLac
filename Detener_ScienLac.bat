@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title ScienLac - Detener

echo ==============================================
echo               ScienLac - Detener
echo ==============================================
echo.

where docker >nul 2>nul
if errorlevel 1 (
    echo Docker no esta disponible. Abra Docker Desktop e intente de nuevo.
    pause
    exit /b 1
)

docker info >nul 2>nul
if errorlevel 1 (
    echo Docker no esta iniciado. Abra Docker Desktop e intente de nuevo.
    pause
    exit /b 1
)

docker compose down
echo.
echo ScienLac se detuvo correctamente.
echo Los datos y los resultados se conservan para la proxima vez.
echo.
pause
endlocal
