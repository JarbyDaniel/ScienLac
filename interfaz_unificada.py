import os

from flask import Flask, render_template, request
from werkzeug.middleware.dispatcher import DispatcherMiddleware

from interfaz_extractor_scienti import app as scienti_app
from interfaz_extractor_scopus import app as scopus_app


scienti_app.config['UNIFIED_INTERFACE'] = True
scopus_app.config['UNIFIED_INTERFACE'] = True

app = Flask(__name__)
app.config['SECRET_KEY'] = 'SUPER SECRETO'
app.config['UNIFIED_INTERFACE'] = True


def _dashboard_url():
    host = request.host.split(':')[0]
    dash_port = int(os.getenv('DASH_PORT', '8051'))
    return f'http://{host}:{dash_port}'


def _register_unified_context(sub_app, active_page):
    @sub_app.context_processor
    def inject_unified_nav():
        return {
            'unified_active_page': active_page,
            'unified_dashboard_url': _dashboard_url(),
        }


_register_unified_context(scienti_app, 'scienti')
_register_unified_context(scopus_app, 'scopus')


@app.route('/')
def home():
    dashboard_url = _dashboard_url()
    return render_template(
        'home_unificada.html',
        dashboard_url=dashboard_url,
        unified_dashboard_url=dashboard_url,
        unified_active_page='home',
    )


@app.route('/health')
def health():
    return {'status': 'ok'}


app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {
    '/scienti': scienti_app,
    '/scopus': scopus_app,
})


if __name__ == '__main__':
    debug = os.getenv('FLASK_DEBUG', '0').lower() in ('1', 'true', 'yes')
    host = os.getenv('APP_HOST', os.getenv('HOST', '127.0.0.1'))
    port = int(os.getenv('EXTRACTOR_PORT', '5000'))
    app.config['ENV'] = 'development' if debug else 'production'
    app.run(host=host, port=port, threaded=True, debug=debug)
