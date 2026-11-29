#!/usr/bin/env python3
"""Start and supervise the ScienLac web application."""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "dashboard" / "assets" / "data"
PREPROCESSED_DIR = DATA_DIR / "preprocessed_data"
EXTRACTED_DIR = DATA_DIR / "extracted_data"
APP_SCRIPT = ROOT / "interfaz_unificada.py"


def _env_int(name, default):
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _app_host():
    return os.getenv("APP_HOST") or os.getenv("HOST") or "127.0.0.1"


def _db_endpoint():
    return os.getenv("DB_HOST", "localhost"), _env_int("DB_PORT", 5432)


def _tcp_open(host, port, timeout=1.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_database(required, timeout=60):
    host, port = _db_endpoint()
    deadline = time.monotonic() + max(timeout, 0)
    last_warning = 0.0

    while True:
        if _tcp_open(host, port):
            print(f"[orchestator] PostgreSQL disponible en {host}:{port}")
            return True

        if time.monotonic() >= deadline:
            message = f"No se pudo conectar a PostgreSQL en {host}:{port}"
            if required:
                raise SystemExit(
                    f"{message}. Revise DB_HOST/DB_PORT o inicie la base de datos."
                )
            print(f"[orchestator] aviso: {message}. Se continua sin base de datos.")
            return False

        now = time.monotonic()
        if now - last_warning >= 5:
            print(f"[orchestator] esperando PostgreSQL en {host}:{port}...")
            last_warning = now
        time.sleep(1)


def prepare_data(seed=True):
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    PREPROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if not seed or any(PREPROCESSED_DIR.glob("*.csv")):
        return

    sources = sorted(DATA_DIR.glob("*.csv"))
    if not sources:
        print(
            "[orchestator] aviso: no hay CSV de respaldo para el dashboard. "
            "Ejecute el preprocesamiento desde Inicio."
        )
        return

    for source in sources:
        shutil.copy2(source, PREPROCESSED_DIR / source.name)
    print(
        f"[orchestator] dashboard inicializado con {len(sources)} archivos CSV "
        f"desde {DATA_DIR}"
    )


def _pump_output(stream):
    try:
        for line in iter(stream.readline, ""):
            print(f"[extractor] {line.rstrip()}", flush=True)
    except (ValueError, OSError):
        pass
    finally:
        try:
            stream.close()
        except OSError:
            pass


def _start_app():
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["APP_HOST"] = _app_host()
    env["EXTRACTOR_PORT"] = str(_env_int("EXTRACTOR_PORT", 5000))
    print(f"[orchestator] iniciando interfaz: {sys.executable} {APP_SCRIPT}")
    process = subprocess.Popen(
        [sys.executable, str(APP_SCRIPT)],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    threading.Thread(
        target=_pump_output,
        args=(process.stdout,),
        daemon=True,
    ).start()
    return process


def _stop_app(process):
    if process is None or process.poll() is not None:
        return
    print("[orchestator] deteniendo interfaz...")
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def _supervise(restart=True):
    stop = threading.Event()

    def handle_signal(signum, frame):
        stop.set()

    previous_handlers = {}
    for signum in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[signum] = signal.signal(signum, handle_signal)

    port = _env_int("EXTRACTOR_PORT", 5000)
    print("=" * 64)
    print(" ScienLac orchestrator")
    print(f"   interfaz   http://localhost:{port}")
    print("=" * 64)

    process = _start_app()
    started_at = time.monotonic()
    attempts = 0

    try:
        while not stop.is_set():
            return_code = process.poll()
            if return_code is not None:
                print(
                    f"[orchestator] la interfaz termino con codigo {return_code}",
                    flush=True,
                )
                if not restart:
                    return return_code or 1

                lifetime = time.monotonic() - started_at
                if lifetime >= 60:
                    attempts = 0
                attempts += 1
                delay = min(30, 2 ** min(attempts, 5))
                print(
                    f"[orchestator] reiniciando interfaz en {delay}s "
                    f"(intento {attempts})"
                )
                if stop.wait(delay):
                    break
                process = _start_app()
                started_at = time.monotonic()
                continue

            stop.wait(0.5)
    finally:
        _stop_app(process)
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)

    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="orchestator.py",
        description="Ejecuta y supervisa la interfaz unificada de ScienLac.",
    )
    parser.add_argument(
        "--no-restart",
        action="store_true",
        help="No reiniciar la interfaz si termina inesperadamente.",
    )
    parser.add_argument(
        "--no-seed",
        action="store_true",
        help="No copiar los CSV de respaldo a preprocessed_data.",
    )
    parser.add_argument(
        "--no-db-wait",
        action="store_true",
        help="No esperar a que PostgreSQL este disponible.",
    )
    parser.add_argument(
        "--db-timeout",
        type=int,
        default=_env_int("DB_WAIT_TIMEOUT", 60),
        help="Segundos maximos de espera para PostgreSQL (default: 60).",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    prepare_data(seed=not args.no_seed)
    if not args.no_db_wait:
        wait_for_database(required=False, timeout=args.db_timeout)
    return _supervise(restart=not args.no_restart)


if __name__ == "__main__":
    raise SystemExit(main())
