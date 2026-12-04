"""Cyberstead application factory."""
import logging
from pathlib import Path

from flask import Flask, render_template
from sqlalchemy import event
from sqlalchemy.engine import Engine

from config import Config, DEV_SECRET_KEY, INSTANCE_DIR

from .extensions import csrf, db, login_manager

logger = logging.getLogger(__name__)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Enforce foreign keys on every SQLite connection."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


_ERROR_PAGE = (
    "<!DOCTYPE html><html><head><title>{code} {title} - Cyberstead</title></head>"
    "<body><h1>{code} {title}</h1><p>{message}</p>"
    '<p><a href="/">Back to the Cyberstead front page</a></p></body></html>'
)


def _error_response(code, title, message):
    """Render the portal-styled error page; fall back to plain HTML if that fails."""
    try:
        return render_template(f"errors/{code}.html"), code
    except Exception:
        logger.exception("Could not render the %s error page", code)
        return _ERROR_PAGE.format(code=code, title=title, message=message), code


def _register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(error):
        return _error_response(403, "Forbidden", "You do not have permission to visit this page.")

    @app.errorhandler(404)
    def not_found(error):
        return _error_response(404, "Not Found", "This page could not be found. It may be under construction.")

    @app.errorhandler(500)
    def server_error(error):
        try:
            db.session.rollback()
        except Exception:
            logger.exception("Session rollback failed while handling a 500")
        return _error_response(500, "Server Error", "Something went wrong. Please try again later.")


def create_app(config=None):
    """Build the Flask app. `config` may be a config class, object or dict."""
    app = Flask(__name__, instance_path=str(INSTANCE_DIR))
    app.config.from_object(Config)
    if isinstance(config, dict):
        app.config.update(config)
    elif config is not None:
        app.config.from_object(config)

    if app.config["SECRET_KEY"] == DEV_SECRET_KEY:
        if app.config.get("APP_ENV") == "production":
            raise RuntimeError("SECRET_KEY must be set when APP_ENV=production")
        logger.warning("Using the insecure development SECRET_KEY")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    _register_error_handlers(app)

    from . import models  # noqa: F401  (registers tables on db.metadata)

    with app.app_context():
        db.create_all()
    # Blueprints are registered here as the route modules are added.
    from .routes import auth, connections, editor, portal, rings, websites
    app.register_blueprint(auth.bp)
    app.register_blueprint(connections.bp)
    app.register_blueprint(portal.bp)
    app.register_blueprint(rings.bp)
    app.register_blueprint(editor.bp)
    app.register_blueprint(websites.bp)

    return app
