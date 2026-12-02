"""Authentication: registration, login, logout, redirects and CSRF."""
import re

import pytest

from app import create_app
from app.extensions import db
from app.models import User
from config import TestConfig

PASSWORD = "correct-horse-battery"


def register(client, username="alice", password=PASSWORD, **kwargs):
    return client.post(
        "/register", data={"username": username, "password": password}, **kwargs
    )


def login(client, username="alice", password=PASSWORD, url="/login"):
    return client.post(url, data={"username": username, "password": password})


def test_register_creates_hashed_user_and_logs_in(client):
    resp = register(client, username="Alice")
    assert resp.status_code == 302
    user = User.query.filter_by(username="alice").one()
    assert user.password_hash != PASSWORD
    assert PASSWORD not in user.password_hash
    # Logged in: logout (login_required) is now accepted.
    resp = client.post("/logout")
    assert resp.status_code == 302
    assert "/login" not in resp.headers["Location"]


def test_register_duplicate_username_rejected(client):
    register(client)
    client.post("/logout")
    resp = register(client, username="ALICE")
    assert resp.status_code == 400
    assert b"already taken" in resp.data
    assert User.query.count() == 1


@pytest.mark.parametrize("password", ["short", "", "x" * 129])
def test_register_bad_password_rejected(client, password):
    resp = register(client, password=password)
    assert resp.status_code == 400
    assert User.query.count() == 0


@pytest.mark.parametrize("username", ["", "ab", "has space", "bad!name", "a" * 33])
def test_register_bad_username_rejected(client, username):
    resp = register(client, username=username)
    assert resp.status_code == 400
    assert User.query.count() == 0


def test_login_and_logout(client):
    register(client)
    client.post("/logout")
    resp = login(client, username="ALICE")
    assert resp.status_code == 302
    resp = client.post("/logout")
    assert resp.status_code == 302
    # Session ended: logout now redirects to the login page.
    resp = client.post("/logout")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_login_failure_message_is_generic(client):
    register(client)
    client.post("/logout")
    wrong_pw = login(client, password="not-the-password")
    unknown = login(client, username="nobody")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert b"Invalid username or password." in wrong_pw.data
    assert b"Invalid username or password." in unknown.data


def test_logout_requires_login_and_redirects_with_next(client):
    resp = client.post("/logout")
    assert resp.status_code == 302
    location = resp.headers["Location"]
    assert "/login" in location
    assert "next=" in location


def test_logout_rejects_get(client):
    assert client.get("/logout").status_code == 405


@pytest.mark.parametrize(
    "target",
    [
        "https://evil.example/",
        "//evil.example/",
        "http://evil.example/path",
        "/\\evil.example",
        "javascript:alert(1)",
    ],
)
def test_login_rejects_open_redirect(client, target):
    register(client)
    client.post("/logout")
    resp = login(client, url=f"/login?next={target}")
    assert resp.status_code == 302
    assert "evil.example" not in resp.headers["Location"]
    assert "javascript" not in resp.headers["Location"]
    assert resp.headers["Location"] == "/dashboard"


def test_login_follows_safe_next(client):
    register(client)
    client.post("/logout")
    resp = login(client, url="/login?next=/some/page")
    assert resp.status_code == 302
    assert resp.headers["Location"] == "/some/page"


# --- CSRF -----------------------------------------------------------------


@pytest.fixture
def csrf_client(tmp_path):
    class _CsrfConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'csrf.db'}"
        WTF_CSRF_ENABLED = True

    flask_app = create_app(_CsrfConfig)
    with flask_app.app_context():
        db.create_all()
        yield flask_app.test_client()
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def test_register_without_csrf_token_rejected(csrf_client):
    resp = register(csrf_client)
    assert resp.status_code in (400, 403)
    assert User.query.count() == 0


def test_login_without_csrf_token_rejected(csrf_client):
    resp = login(csrf_client)
    assert resp.status_code in (400, 403)
    assert b"Invalid username or password." not in resp.data


def test_register_with_valid_csrf_token_succeeds(csrf_client):
    page = csrf_client.get("/register")
    match = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', page.data) or re.search(
        rb'value="([^"]+)"[^>]*name="csrf_token"', page.data
    )
    assert match, "register form should include a CSRF token"
    resp = csrf_client.post(
        "/register",
        data={
            "username": "bob",
            "password": PASSWORD,
            "csrf_token": match.group(1).decode(),
        },
    )
    assert resp.status_code == 302
    assert User.query.filter_by(username="bob").count() == 1
