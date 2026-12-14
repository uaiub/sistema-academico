"""Sistema Académico – fábrica de la aplicación Flask."""
import os
import secrets
import time

from flask import Flask, abort, render_template, request, session

from . import db

START_TIME = time.time()


def _read_version():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "VERSION")
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return "0.0.0"


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion"),
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "academico.db")),
        APP_ENV=os.environ.get("APP_ENV", "development"),
        APP_VERSION=os.environ.get("APP_VERSION") or _read_version(),
        SEED_DEMO=os.environ.get("SEED_DEMO", "1") == "1",
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "admin123"),
        DOCENTE_PASSWORD=os.environ.get("DOCENTE_PASSWORD", "docente123"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)
    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()

    from .routes import bp

    app.register_blueprint(bp)

    @app.before_request
    def csrf_protect():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf", "")
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)

    @app.context_processor
    def inject_globals():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {
            "csrf_token": session["csrf"],
            "app_version": app.config["APP_VERSION"],
            "app_env": app.config["APP_ENV"],
            "show_demo": app.config["ADMIN_PASSWORD"] == "admin123",
        }

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    def _error(code, title, message):
        return render_template("error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(_e):
        return _error(400, "Solicitud no válida", "El formulario expiró o es inválido. Recarga la página e inténtalo de nuevo.")

    @app.errorhandler(403)
    def forbidden(_e):
        return _error(403, "Acceso denegado", "Tu rol no tiene permisos para realizar esta acción.")

    @app.errorhandler(404)
    def not_found(_e):
        return _error(404, "Página no encontrada", "El recurso que buscas no existe o fue eliminado.")

    return app
