#!/usr/bin/env python3
"""Orchestrator for the ScienLac project.

It starts the web applications (dashboard and extractor interfaces), runs the
batch extraction/preprocessing jobs and can control the docker compose stack.
"""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "dashboard" / "assets" / "data"
PREPROCESSED_DIR = DATA_DIR / "preprocessed_data"
EXTRACTED_DIR = DATA_DIR / "extracted_data"
SCOPUS_KEY_FILE = ROOT / "scopus" / "key.txt"

SERVICE_ORDER = ("dashboard", "extractor")
SERVICE_ALIASES = {
    "dashboard": "dashboard",
    "dash": "dashboard",
    "extractor": "extractor",
    "interfaz": "extractor",
    "unificado": "extractor",
    "scienti": "extractor",
    "cvlac": "extractor",
    "gruplac": "extractor",
    "scopus": "extractor",
}


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _app_host() -> str:
    return os.getenv("APP_HOST") or os.getenv("HOST") or "127.0.0.1"


def _db_endpoint() -> tuple:
    return os.getenv("DB_HOST", "localhost"), _env_int("DB_PORT", 5432)


@dataclass(frozen=True)
class Service:
    key: str
    description: str
    script: Path
    cwd: Path
    port: int
    extra_env: Dict[str, str] = field(default_factory=dict)

    @property
    def url(self) -> str:
        return f"http://localhost:{self.port}"

    def environment(self) -> Dict[str, str]:
        env = os.environ.copy()
        env.setdefault("PYTHONUNBUFFERED", "1")
        env["APP_HOST"] = _app_host()
        env.update(self.extra_env)
        return env


def build_services() -> Dict[str, Service]:
    dashboard_cwd = ROOT / "dashboard"
    return {
        "dashboard": Service(
            key="dashboard",
            description="Dashboard Dash",
            script=dashboard_cwd / "index.py",
            cwd=dashboard_cwd,
            port=_env_int("DASH_PORT", 8051),
            extra_env={"DASH_PORT": str(_env_int("DASH_PORT", 8051))},
        ),
        "extractor": Service(
            key="extractor",
            description="Interfaz unificada Scienti/Scopus",
            script=ROOT / "interfaz_unificada.py",
            cwd=ROOT,
            port=_env_int("EXTRACTOR_PORT", 5000),
            extra_env={"EXTRACTOR_PORT": str(_env_int("EXTRACTOR_PORT", 5000))},
        ),
    }


def _select_services(names: Iterable[str]) -> List[Service]:
    services = build_services()
    selected: List[Service] = []
    unknown: List[str] = []

    for name in names:
        key = SERVICE_ALIASES.get(name.lower())
        if key is None:
            unknown.append(name)
        elif services[key] not in selected:
            selected.append(services[key])

    if unknown:
        valid = ", ".join(SERVICE_ORDER)
        raise SystemExit(
            f"Servicio(s) desconocido(s): {', '.join(unknown)}. "
            f"Use uno de: {valid}."
        )
    if not selected:
        selected = [services[key] for key in SERVICE_ORDER]
    return selected


def _tcp_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_database(required: bool, timeout: int = 60) -> bool:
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


def prepare_data(seed: bool = True) -> None:
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    PREPROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if not seed or any(PREPROCESSED_DIR.glob("*.csv")):
        return

    sources = sorted(DATA_DIR.glob("*.csv"))
    if not sources:
        print(
            "[orchestator] aviso: no hay CSV de respaldo para el dashboard. "
            "Ejecute 'preprocess' despues de extraer o restaurar los datos."
        )
        return

    for source in sources:
        shutil.copy2(source, PREPROCESSED_DIR / source.name)
    print(
        f"[orchestator] dashboard inicializado con {len(sources)} archivos CSV "
        f"desde {DATA_DIR}"
    )


def _pump_output(prefix: str, stream) -> None:
    try:
        for line in iter(stream.readline, ""):
            print(f"{prefix} {line.rstrip()}", flush=True)
    except (ValueError, OSError):
        pass
    finally:
        try:
            stream.close()
        except OSError:
            pass


def _start_service(service: Service) -> subprocess.Popen:
    command = [sys.executable, str(service.script)]
    print(f"[orchestator] iniciando {service.key}: {' '.join(command)}")
    process = subprocess.Popen(
        command,
        cwd=str(service.cwd),
        env=service.environment(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    prefix = f"[{service.key:>9}]"
    threading.Thread(
        target=_pump_output,
        args=(prefix, process.stdout),
        daemon=True,
    ).start()
    return process


def _stop_processes(processes: Dict[str, subprocess.Popen]) -> None:
    if not processes:
        return
    print("[orchestator] deteniendo servicios...")
    for process in processes.values():
        if process.poll() is None:
            process.terminate()

    deadline = time.monotonic() + 10
    for process in processes.values():
        remaining = max(0.0, deadline - time.monotonic())
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            process.kill()
    processes.clear()


def _supervise(services: List[Service], restart: bool) -> int:
    processes: Dict[str, subprocess.Popen] = {}
    started_at: Dict[str, float] = {}
    attempts: Dict[str, int] = {}
    next_start: Dict[str, float] = {}
    stop = threading.Event()

    def handle_signal(signum, frame):
        stop.set()

    previous_handlers = {}
    for signum in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[signum] = signal.signal(signum, handle_signal)

    print("=" * 64)
    print(" ScienLac orchestrator")
    for service in services:
        print(f"   {service.key:<10} {service.description:<24} {service.url}")
    print("=" * 64)

    for service in services:
        processes[service.key] = _start_service(service)
        started_at[service.key] = time.monotonic()

    try:
        while not stop.is_set():
            now = time.monotonic()

            for service in services:
                key = service.key
                process = processes.get(key)

                if process is None:
                    due = next_start.get(key)
                    if due is not None and now >= due:
                        processes[key] = _start_service(service)
                        started_at[key] = time.monotonic()
                        next_start.pop(key, None)
                    continue

                return_code = process.poll()
                if return_code is None:
                    continue

                processes.pop(key, None)
                print(
                    f"[orchestator] {key} termino con codigo {return_code}",
                    flush=True,
                )

                if not restart or stop.is_set():
                    continue

                lifetime = now - started_at.get(key, now)
                if lifetime >= 60:
                    attempts[key] = 0
                attempts[key] = attempts.get(key, 0) + 1
                delay = min(30, 2 ** min(attempts[key], 5))
                next_start[key] = now + delay
                print(
                    f"[orchestator] reiniciando {key} en {delay}s "
                    f"(intento {attempts[key]})"
                )

            if not processes and not next_start:
                print("[orchestator] no quedan servicios activos")
                return 1

            stop.wait(0.5)
    finally:
        _stop_processes(processes)
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)

    return 0


def _run_python_script(script: Path) -> int:
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    print(f"[orchestator] ejecutando {script.relative_to(ROOT)}")
    return subprocess.call([sys.executable, str(script)], cwd=str(ROOT), env=env)


def _scopus_credentials_available() -> bool:
    api_key = os.getenv("SCOPUS_API_KEY")
    token = os.getenv("SCOPUS_INST_TOKEN")
    if api_key and token:
        return True
    return SCOPUS_KEY_FILE.is_file()


def cmd_extract() -> int:
    prepare_data(seed=False)
    wait_for_database(required=True)

    if not _scopus_credentials_available():
        print(
            "[orchestator] faltan credenciales de Scopus. Defina "
            "SCOPUS_API_KEY y SCOPUS_INST_TOKEN o cree scopus/key.txt."
        )
        return 2

    return _run_python_script(ROOT / "main.py")


def cmd_preprocess() -> int:
    prepare_data(seed=False)
    wait_for_database(required=True)
    return _run_python_script(ROOT / "preprocessing.py")


def cmd_pipeline() -> int:
    return_code = cmd_extract()
    if return_code != 0:
        return return_code
    return cmd_preprocess()


def cmd_up(names: Iterable[str], restart: bool, seed: bool, wait_db: bool,
           db_timeout: int) -> int:
    prepare_data(seed=seed)
    if wait_db:
        wait_for_database(required=False, timeout=db_timeout)
    return _supervise(_select_services(names), restart=restart)


def cmd_status() -> int:
    host, port = _db_endpoint()
    print("ScienLac status")
    print(f"  directorio       {ROOT}")
    print(
        f"  PostgreSQL       {'UP' if _tcp_open(host, port) else 'DOWN'} "
        f"({host}:{port})"
    )

    for service in build_services().values():
        state = "UP" if _tcp_open("127.0.0.1", service.port) else "DOWN"
        print(f"  {service.key:<16} {state:<4} {service.url}")

    print(f"  CSV dashboard    {len(list(PREPROCESSED_DIR.glob('*.csv')))} archivos")
    print(f"  CSV extraidos    {len(list(EXTRACTED_DIR.glob('*.csv')))} archivos")
    key_state = "configuradas" if _scopus_credentials_available() else "faltantes"
    print(f"  Credenciales Scopus {key_state}")
    return 0


def cmd_list() -> int:
    for service in build_services().values():
        print(f"{service.key:<10} {service.port:<5} {service.description}")
    return 0


def _docker_compose(args: argparse.Namespace) -> int:
    if shutil.which("docker") is None:
        print("[orchestator] docker no esta disponible en este entorno.")
        return 2

    compose = ["docker", "compose"]
    action = args.action

    if action == "up":
        command = compose + ["up", "--build", "-d"] + args.services
    elif action == "down":
        command = compose + ["down"]
        if args.volumes:
            command.append("-v")
        command += args.services
    elif action == "build":
        command = compose + ["build"] + args.services
    elif action == "logs":
        command = compose + ["logs", "--tail", str(args.tail)]
        if args.follow:
            command.append("-f")
        command += args.services
    elif action == "restart":
        command = compose + ["restart"] + args.services
    else:
        command = compose + ["ps"]

    print(f"[orchestator] {' '.join(command)}")
    return subprocess.call(command, cwd=str(ROOT))


def _add_service_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "services",
        nargs="*",
        metavar="SERVICIO",
        help="dashboard o extractor (interfaz Scienti/Scopus). Vacio = todos.",
    )
    parser.add_argument(
        "--no-restart",
        action="store_true",
        help="No reiniciar los servicios si terminan inesperadamente.",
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="orchestator.py",
        description="Gestor de ejecucion del proyecto ScienLac.",
    )
    subparsers = parser.add_subparsers(dest="command")

    for name, aliases, help_text in (
        ("up", ["start", "serve"], "Inicia los servicios web y los supervisa."),
        ("dashboard", [], "Inicia solo el dashboard."),
        ("extractor", [], "Inicia solo la interfaz unificada Scienti/Scopus."),
    ):
        sub = subparsers.add_parser(name, aliases=aliases, help=help_text)
        _add_service_options(sub)

    subparsers.add_parser(
        "extract", help="Ejecuta la extraccion masiva (main.py)."
    )
    subparsers.add_parser(
        "preprocess", help="Ejecuta el preprocesamiento (preprocessing.py)."
    )
    subparsers.add_parser(
        "pipeline", help="Ejecuta extraccion y luego preprocesamiento."
    )
    subparsers.add_parser("status", help="Muestra el estado de los servicios.")
    subparsers.add_parser("list", help="Lista los servicios disponibles.")

    docker = subparsers.add_parser(
        "docker", help="Controla el stack de docker compose."
    )
    docker.add_argument(
        "action",
        choices=["up", "down", "build", "logs", "ps", "restart"],
    )
    docker.add_argument("-v", "--volumes", action="store_true",
                        help="Eliminar volumenes al ejecutar 'down'.")
    docker.add_argument("-f", "--follow", action="store_true",
                        help="Seguir los logs.")
    docker.add_argument("--tail", type=int, default=200)
    docker.add_argument("services", nargs="*")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "up"

    if command in ("up", "start", "serve"):
        return cmd_up(
            getattr(args, "services", []),
            restart=not getattr(args, "no_restart", False),
            seed=not getattr(args, "no_seed", False),
            wait_db=not getattr(args, "no_db_wait", False),
            db_timeout=getattr(args, "db_timeout", _env_int("DB_WAIT_TIMEOUT", 60)),
        )
    if command in ("dashboard", "extractor"):
        return _supervise(
            _select_services([command]),
            restart=not getattr(args, "no_restart", False),
        )
    if command == "extract":
        return cmd_extract()
    if command == "preprocess":
        return cmd_preprocess()
    if command == "pipeline":
        return cmd_pipeline()
    if command == "status":
        return cmd_status()
    if command == "list":
        return cmd_list()
    if command == "docker":
        return _docker_compose(args)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
