"""Public Homestead pages: rendering, canonical redirect, visibility, counter."""
from datetime import datetime, timezone

import pytest

from app.extensions import db
from app.models import User, Website

PASSWORD = "correct-horse-battery"


def make_site(username, site_number, published=True, category="QuarterMile"):
    user = User(username=username, password_hash="x")
    db.session.add(user)
    db.session.flush()
    site = Website(
        owner_id=user.id,
        site_number=site_number,
        title=f"{username} draft title",
        content_md=f"{username} draft body",
        customisation={},
        category=category,
    )
    if published:
        site.is_published = True
        site.published_title = f"{username} public title"
        site.published_content_md = f"{username} public body"
        site.published_customisation = {}
        site.published_at = datetime.now(timezone.utc)
    db.session.add(site)
    db.session.commit()
    return site


def login_as(client, username):
    from flask import g
    from werkzeug.security import generate_password_hash

    # The fixture's app context is reused by test-client requests, so Flask-Login's
    # cached user on ``g`` would leak between clients. Clear it.
    g.pop("_login_user", None)
    User.query.filter_by(username=username).one().password_hash = generate_password_hash(PASSWORD)
    db.session.commit()
    resp = client.post("/login", data={"username": username, "password": PASSWORD})
    assert resp.status_code == 302


def url(site, segment="QuarterMile"):
    return f"/{segment}/{site.site_number}/"


def test_published_page_renders_sanitised_published_content(client):
    site = make_site("alice", 1001)
    site.published_content_md = (
        "Hello **world**\n\n<script>alert('xss')</script>\n\n[bad](javascript:alert(1))"
    )
    site.content_md = "UNPUBLISHED DRAFT TEXT"
    db.session.commit()

    resp = client.get(url(site))
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "<strong>world</strong>" in body
    assert "alice public title" in body
    assert "<script>alert" not in body
    assert "alert('xss')" not in body
    assert "javascript:" not in body
    assert "UNPUBLISHED DRAFT TEXT" not in body


def test_wrong_neighbourhood_redirects_to_canonical(client):
    site = make_site("alice", 1002, category="MoshPit")
    resp = client.get(url(site, "QuarterMile"))
    assert resp.status_code == 301
    assert resp.headers["Location"].endswith(f"/MoshPit/{site.site_number}/")


def test_unknown_site_number_404(client):
    assert client.get("/QuarterMile/99999/").status_code == 404


@pytest.mark.parametrize("state", ["draft", "unpublished"])
@pytest.mark.parametrize("viewer", ["anonymous", "other"])
def test_non_published_returns_404_for_others(client, state, viewer):
    site = make_site("alice", 1004, published=False)
    if state == "unpublished":
        # Previously published, then taken down: published_* kept but flag off.
        site.published_title = "old title"
        site.published_content_md = "old body"
        site.published_customisation = {}
        site.is_published = False
        db.session.commit()
    if viewer == "other":
        make_site("bob", 1005)
        login_as(client, "bob")

    assert client.get(url(site)).status_code == 404
    # Wrong segment must not leak existence via redirect either.
    assert client.get(url(site, "MoshPit")).status_code == 404
    assert db.session.get(Website, site.id).visitor_count == 0


def test_owner_can_view_own_unpublished_draft(client):
    site = make_site("alice", 1006, published=False)
    login_as(client, "alice")
    resp = client.get(url(site))
    assert resp.status_code == 200
    assert "alice draft title" in resp.get_data(as_text=True)


def test_visitor_counter_increments_for_visitors_not_owner(client, app):
    site = make_site("alice", 1007)
    make_site("bob", 1008)

    client.get(url(site))
    client.get(url(site))
    assert db.session.get(Website, site.id).visitor_count == 2

    login_as(client, "bob")
    client.get(url(site))
    db.session.expire_all()
    assert db.session.get(Website, site.id).visitor_count == 3

    other = app.test_client()
    login_as(other, "alice")
    other.get(url(site))
    other.get(url(site))
    db.session.expire_all()
    assert db.session.get(Website, site.id).visitor_count == 3
