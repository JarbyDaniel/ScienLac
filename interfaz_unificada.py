import hmac
import os
import secrets
import socket
import sys
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request, session
from werkzeug.middleware.dispatcher import DispatcherMiddleware

from interfaz_extractor_scienti import app as scienti_app
from interfaz_extractor_scopus import app as scopus_app
from process_manager import JOBS, ProcessManager


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_DIR = os.path.join(PROJECT_DIR, 'dashboard')

os.environ.setdefault('DASH_MOUNT_PATH', '/dashboard/')
sys.path.insert(0, DASHBOARD_DIR)
import index as dashboard_index

scienti_app.config['UNIFIED_INTERFACE'] = True
scopus_app.config['UNIFIED_INTERFACE'] = True

app = Flask(__name__)
app.config['SECRET_KEY'] = 'SUPER SECRETO'
app.config['UNIFIED_INTERFACE'] = True
app.config['SESSION_COOKIE_NAME'] = 'scienlac_process'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

manager = ProcessManager(PROJECT_DIR)


def _register_unified_context(sub_app, active_page):
    @sub_app.context_processor
    def inject_unified_nav():
        return {'unified_active_page': active_page}


_register_unified_context(scienti_app, 'scienti')
_register_unified_context(scopus_app, 'scopus')


def _csrf_token():
    token = session.get('process_csrf')
    if not token:
        token = secrets.token_urlsafe(32)
        session['process_csrf'] = token
    return token


def _csrf_ok():
    token = session.get('process_csrf')
    supplied = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token')
    return bool(token and supplied) and hmac.compare_digest(token, supplied)


def _database_ready():
    host = os.getenv('DB_HOST', 'localhost')
    port = int(os.getenv('DB_PORT', '5432'))
    try:
        with socket.create_connection((host, port), timeout=2):
            return True
    except OSError:
        return False


def _scopus_credentials_from_request():
    api_key = (request.form.get('apikey') or '').strip()
    token = (request.form.get('token') or '').strip()
    if api_key or token:
        if not (api_key and token):
            return None, 'Complete el Apikey y el Token de Scopus.'
        return {'SCOPUS_API_KEY': api_key, 'SCOPUS_INST_TOKEN': token}, None

    if os.getenv('SCOPUS_API_KEY') and os.getenv('SCOPUS_INST_TOKEN'):
        return {}, None
    if (Path(PROJECT_DIR) / 'scopus' / 'key.txt').is_file():
        return {}, None
    return None, (
        'Configure SCOPUS_API_KEY y SCOPUS_INST_TOKEN en .env '
        'o ingrese las credenciales en el formulario.'
    )


@app.route('/')
def home():
    return render_template(
        'home_unificada.html',
        unified_active_page='home',
        process_csrf=_csrf_token(),
        process_jobs=JOBS,
    )


@app.route('/health')
def health():
    return {'status': 'ok'}


@app.post('/procesos/iniciar')
def start_process():
    if not _csrf_ok():
        return jsonify(ok=False, error='Token de seguridad inválido.'), 403

    job = request.form.get('job', '')
    if job not in JOBS:
        return jsonify(ok=False, error='Proceso no válido.'), 400
    if not _database_ready():
        return jsonify(
            ok=False,
            error='PostgreSQL no está disponible. Revise la base de datos.',
        ), 503

    env_overrides = {}
    if JOBS[job]['requires_scopus']:
        env_overrides, error = _scopus_credentials_from_request()
        if error:
            return jsonify(ok=False, error=error), 400

    started, message = manager.start(job, env_overrides)
    status_code = 200 if started else 409
    return jsonify(ok=started, message=message, process=manager.status()), status_code


@app.get('/procesos/estado')
def process_status():
    return jsonify(manager.status())


@app.post('/procesos/detener')
def stop_process():
    if not _csrf_ok():
        return jsonify(ok=False, error='Token de seguridad inválido.'), 403
    stopped, message = manager.stop()
    status_code = 200 if stopped else 409
    return jsonify(ok=stopped, message=message, process=manager.status()), status_code


@app.post('/procesos/reiniciar')
def restart_process():
    if not _csrf_ok():
        return jsonify(ok=False, error='Token de seguridad inválido.'), 403
    if manager.status()['status'] == 'running':
        return jsonify(ok=False, error='Hay un proceso en ejecución.'), 409

    def restart_later():
        time.sleep(1.5)
        os._exit(0)

    threading.Thread(target=restart_later, daemon=True).start()
    return jsonify(
        ok=True,
        message='Reiniciando la interfaz para recargar los datos del dashboard.',
    )


app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {
    '/scienti': scienti_app,
    '/scopus': scopus_app,
    '/dashboard': dashboard_index.server,
})


if __name__ == '__main__':
    debug = os.getenv('FLASK_DEBUG', '0').lower() in ('1', 'true', 'yes')
    host = os.getenv('APP_HOST', os.getenv('HOST', '127.0.0.1'))
    port = int(os.getenv('EXTRACTOR_PORT', '5000'))
    app.config['ENV'] = 'development' if debug else 'production'
    app.run(host=host, port=port, threaded=True, debug=debug)
