"""Helpers for the webring route tests."""
from contextlib import contextmanager

from flask import g, template_rendered

from app import create_app
from app.extensions import db
from app.models import User
from app.routes.websites import canonical_segment
from config import TestConfig

PASSWORD = "correct-horse-battery"


def login_as(app, username):
    """A fresh client logged in as `username`."""
    from werkzeug.security import generate_password_hash
    g.pop("_login_user", None)
    User.query.filter_by(username=username).one().password_hash = generate_password_hash(PASSWORD)
    db.session.commit()
    client = app.test_client()
    assert client.post("/login", data={"username": username, "password": PASSWORD}).status_code == 302
    g.pop("_login_user", None)
    return client


def page_url(site, ring=None):
    url = f"/{canonical_segment(site)}/{site.site_number}/"
    return url + (f"?ring={ring}" if ring is not None else "")


@contextmanager
def captured_contexts():
    """Collect (template name, context) for every template rendered in the block."""
    app_ = _current_app()
    seen = []

    def record(sender, template, context, **extra):
        seen.append((template.name, context))

    template_rendered.connect(record, app_)
    try:
        yield seen
    finally:
        template_rendered.disconnect(record, app_)


def _current_app():
    from flask import current_app
    return current_app._get_current_object()


def csrf_app(tmp_path):
    class _Csrf(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'csrf.db'}"
        WTF_CSRF_ENABLED = True
    return create_app(_Csrf)
