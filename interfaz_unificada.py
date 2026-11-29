import os
import sys

from flask import Flask, render_template
from werkzeug.middleware.dispatcher import DispatcherMiddleware

from interfaz_extractor_scienti import app as scienti_app
from interfaz_extractor_scopus import app as scopus_app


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


def _register_unified_context(sub_app, active_page):
    @sub_app.context_processor
    def inject_unified_nav():
        return {'unified_active_page': active_page}


_register_unified_context(scienti_app, 'scienti')
_register_unified_context(scopus_app, 'scopus')


@app.route('/')
def home():
    return render_template(
        'home_unificada.html',
        unified_active_page='home',
    )


@app.route('/health')
def health():
    return {'status': 'ok'}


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
