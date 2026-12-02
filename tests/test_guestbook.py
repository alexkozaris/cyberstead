"""Guestbook: login required, availability rules, validation, escaping, deletion rights."""
import re
import pytest
from flask import g
from app import create_app
from app.extensions import db
from app.models import GUESTBOOK_MESSAGE_MAX, GuestbookEntry, User
from app.routes.websites import canonical_segment
from config import TestConfig
from tests.test_connections import PASSWORD, make_site


def enable_guestbook(site, on=True):
    site.published_customisation = {"guestbook": on}
    db.session.commit()


def user_client(app, username):
    """Fresh client logged in as username (clears the shared-context user cache)."""
    from werkzeug.security import generate_password_hash
    g.pop("_login_user", None)
    User.query.filter_by(username=username).one().password_hash = generate_password_hash(PASSWORD)
    db.session.commit()
    c = app.test_client()
    assert c.post("/login", data={"username": username, "password": PASSWORD}).status_code == 302
    g.pop("_login_user", None)
    return c


def gb_url(site, suffix=""):
    return f"/{canonical_segment(site)}/{site.site_number}/guestbook{suffix}"


def add_entry(site, author, message="hi"):
    e = GuestbookEntry(website_id=site.id, author_id=author.owner_id, message=message)
    db.session.add(e)
    db.session.commit()
    return e


@pytest.fixture
def world(app):
    owner = make_site("owner", 1)
    visitor = make_site("visitor", 2)
    enable_guestbook(owner)
    return owner, visitor


def test_anonymous_post_redirected_to_login(app, world):
    owner, _ = world
    resp = app.test_client().post(gb_url(owner), data={"message": "hello"})
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]
    assert GuestbookEntry.query.count() == 0


def test_logged_in_visitor_can_sign(app, world):
    owner, visitor = world
    c = user_client(app, "visitor")
    resp = c.post(gb_url(owner), data={"message": "  Nice   site! "})
    assert resp.status_code == 302
    entry = GuestbookEntry.query.one()
    assert entry.message == "Nice site!"
    assert entry.author_id == visitor.owner_id and entry.website_id == owner.id
    page = app.test_client().get(f"/{canonical_segment(owner)}/{owner.site_number}/")
    assert b"Nice site!" in page.data


def test_unpublished_or_toggle_off_returns_404(app, world):
    owner, _ = world
    c = user_client(app, "visitor")
    enable_guestbook(owner, on=False)
    assert c.post(gb_url(owner), data={"message": "x"}).status_code == 404
    enable_guestbook(owner, on=True)
    owner.is_published = False
    db.session.commit()
    assert c.post(gb_url(owner), data={"message": "x"}).status_code == 404
    assert GuestbookEntry.query.count() == 0


@pytest.mark.parametrize("message", ["", "   \n\t ", "x" * (GUESTBOOK_MESSAGE_MAX + 1)])
def test_invalid_message_rejected(app, world, message):
    owner, _ = world
    c = user_client(app, "visitor")
    resp = c.post(gb_url(owner), data={"message": message})
    assert resp.status_code == 302 and "gb=invalid" in resp.headers["Location"]
    assert GuestbookEntry.query.count() == 0


def test_max_length_message_accepted(app, world):
    owner, _ = world
    c = user_client(app, "visitor")
    c.post(gb_url(owner), data={"message": "x" * GUESTBOOK_MESSAGE_MAX})
    assert GuestbookEntry.query.count() == 1


def test_html_stored_as_text_and_rendered_escaped(app, world):
    owner, _ = world
    c = user_client(app, "visitor")
    msg = '<script>alert(1)</script><b>bold</b>'
    c.post(gb_url(owner), data={"message": msg})
    assert GuestbookEntry.query.one().message == msg
    html = app.test_client().get(f"/{canonical_segment(owner)}/{owner.site_number}/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<b>bold</b>" not in html


def test_delete_permissions(app, world):
    owner, visitor = world
    third = make_site("third", 3)
    e1 = add_entry(owner, visitor)
    e2 = add_entry(owner, visitor)
    e3 = add_entry(owner, third)
    e1_id, e2_id, e3_id = e1.id, e2.id, e3.id
    del_url = lambda e_id: gb_url(owner, f"/{e_id}/delete")
    # third user cannot delete someone else's entry
    assert user_client(app, "third").post(del_url(e1_id)).status_code == 403
    assert db.session.get(GuestbookEntry, e1_id) is not None
    # author deletes own
    assert user_client(app, "visitor").post(del_url(e1_id)).status_code == 302
    assert db.session.get(GuestbookEntry, e1_id) is None
    # owner deletes any
    oc = user_client(app, "owner")
    assert oc.post(del_url(e2_id)).status_code == 302
    assert oc.post(del_url(e3_id)).status_code == 302
    assert GuestbookEntry.query.count() == 0


def test_delete_entry_from_other_site_404(app, world):
    owner, visitor = world
    other = visitor
    enable_guestbook(other)
    entry = add_entry(other, owner)
    resp = user_client(app, "owner").post(gb_url(owner, f"/{entry.id}/delete"))
    assert resp.status_code == 404
    assert GuestbookEntry.query.count() == 1
    assert user_client(app, "owner").post(gb_url(owner, "/9999/delete")).status_code == 404


def test_guestbook_post_requires_csrf(tmp_path):
    class _Csrf(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'csrf.db'}"
        WTF_CSRF_ENABLED = True
    flask_app = create_app(_Csrf)
    with flask_app.app_context():
        db.create_all()
        owner = make_site("owner", 1)
        enable_guestbook(owner)
        make_site("visitor", 2)
        from werkzeug.security import generate_password_hash
        User.query.filter_by(username="visitor").one().password_hash = generate_password_hash(PASSWORD)
        db.session.commit()
        c = flask_app.test_client()
        token = lambda html: re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
        login_page = c.get("/login").get_data(as_text=True)
        resp = c.post("/login", data={"username": "visitor", "password": PASSWORD,
                                      "csrf_token": token(login_page)})
        assert resp.status_code == 302
        g.pop("_login_user", None)
        assert c.post(gb_url(owner), data={"message": "no token"}).status_code in (400, 403)
        assert GuestbookEntry.query.count() == 0
        page = c.get(f"/{canonical_segment(owner)}/{owner.site_number}/").get_data(as_text=True)
        assert 'name="csrf_token"' in page
        ok = c.post(gb_url(owner), data={"message": "with token", "csrf_token": token(page)})
        assert ok.status_code == 302
        assert GuestbookEntry.query.count() == 1
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
