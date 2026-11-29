import os
import signal
import subprocess
import sys
import threading
from collections import deque
from datetime import datetime
from pathlib import Path


JOBS = {
    "extract": {
        "label": "Extracción masiva",
        "description": "Ejecuta main.py: CvLAC, GrupLAC y Scopus. Recrea las tablas de las bases de datos.",
        "requires_scopus": True,
        "needs_restart": False,
        "steps": [{"label": "main.py", "script": "main.py"}],
    },
    "preprocess": {
        "label": "Preprocesamiento",
        "description": "Ejecuta preprocessing.py sobre las bases de datos.",
        "requires_scopus": False,
        "needs_restart": True,
        "steps": [{"label": "preprocessing.py", "script": "preprocessing.py"}],
    },
    "pipeline": {
        "label": "Pipeline completo",
        "description": "Ejecuta la extracción (recrea las bases) y luego el preprocesamiento.",
        "requires_scopus": True,
        "needs_restart": True,
        "steps": [
            {"label": "main.py", "script": "main.py"},
            {"label": "preprocessing.py", "script": "preprocessing.py"},
        ],
    },
}


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class ProcessManager:
    def __init__(self, root):
        self.root = Path(root)
        self._lock = threading.RLock()
        self._process = None
        self._thread = None
        self._stop_requested = False
        self._logs = deque(maxlen=1200)
        self._state = self._idle_state()

    @staticmethod
    def _idle_state():
        return {
            "status": "idle",
            "job": None,
            "label": None,
            "step": None,
            "message": "Sin procesos en ejecución.",
            "started_at": None,
            "finished_at": None,
            "exit_code": None,
            "needs_restart": False,
        }

    def status(self):
        with self._lock:
            state = dict(self._state)
            state["running"] = state["status"] == "running"
            state["logs"] = list(self._logs)[-300:]
            return state

    def start(self, job, env_overrides=None):
        with self._lock:
            if job not in JOBS:
                return False, "Proceso no válido."
            if self._state["status"] == "running":
                return False, "Ya hay un proceso en ejecución."

            self._logs.clear()
            self._stop_requested = False
            self._state = {
                "status": "running",
                "job": job,
                "label": JOBS[job]["label"],
                "step": "Iniciando...",
                "message": JOBS[job]["description"],
                "started_at": _now(),
                "finished_at": None,
                "exit_code": None,
                "needs_restart": False,
            }
            self._thread = threading.Thread(
                target=self._run,
                args=(job, env_overrides or {}),
                daemon=True,
            )
            self._thread.start()
            return True, "Proceso iniciado."

    def stop(self):
        with self._lock:
            if self._state["status"] != "running":
                return False, "No hay un proceso en ejecución."
            self._stop_requested = True
            self._state["step"] = "Deteniendo..."
            process = self._process
            if process is not None and process.poll() is None:
                self._terminate_process_group(process)
            return True, "Detención solicitada."

    def _append(self, line):
        with self._lock:
            self._logs.append(line)

    def _finish(self, status, exit_code=None, message="", needs_restart=False):
        with self._lock:
            self._state.update({
                "status": status,
                "exit_code": exit_code,
                "message": message,
                "finished_at": _now(),
                "needs_restart": needs_restart,
            })

    def _terminate_process_group(self, process):
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            try:
                process.terminate()
            except ProcessLookupError:
                pass

    def _run(self, job, env_overrides):
        env = os.environ.copy()
        env.update(env_overrides)
        env.setdefault("PYTHONUNBUFFERED", "1")
        steps = JOBS[job]["steps"]

        for index, step in enumerate(steps, start=1):
            if self._stop_requested:
                self._finish("stopped", message="Proceso detenido por el usuario.")
                return

            with self._lock:
                self._state["step"] = f"{step['label']} ({index}/{len(steps)})"
            self._append(f"$ python {step['script']}")

            try:
                process = subprocess.Popen(
                    [sys.executable, str(self.root / step["script"])],
                    cwd=str(self.root),
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    start_new_session=True,
                )
            except OSError as exc:
                self._finish(
                    "error",
                    message=f"No se pudo iniciar {step['label']}: {exc}",
                )
                return

            with self._lock:
                self._process = process

            try:
                for line in process.stdout:
                    self._append(line.rstrip())
            finally:
                if process.stdout:
                    process.stdout.close()

            return_code = process.wait()
            with self._lock:
                self._process = None

            if self._stop_requested:
                self._finish(
                    "stopped",
                    exit_code=return_code,
                    message="Proceso detenido por el usuario.",
                )
                return

            if return_code != 0:
                self._finish(
                    "error",
                    exit_code=return_code,
                    message=(
                        f"{step['label']} terminó con código {return_code}. "
                        "Revise el registro."
                    ),
                )
                return

        self._finish(
            "success",
            exit_code=0,
            message="Proceso completado correctamente.",
            needs_restart=JOBS[job]["needs_restart"],
        )
