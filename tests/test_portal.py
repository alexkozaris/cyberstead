"""Portal pages: landing, What's New, Neighbourhoods, tags, dashboard."""
from datetime import datetime, timedelta, timezone

import pytest
from flask import g

from app.extensions import db
from app.models import Activity, Friendship, User, Website
from app.neighbourhoods import NEIGHBOURHOOD_KEYS
from app.routes.portal import WHATS_NEW_PAGE_SIZE
from app.services import friendships

PASSWORD = "correct-horse-battery"
BASE_TIME = datetime(2024, 1, 1, tzinfo=timezone.utc)
_counter = [0]


def make_site(username, published=True, category="QuarterMile", tags=None, pending=False):
    _counter[0] += 1
    user = User(username=username, password_hash="x")
    db.session.add(user)
    db.session.flush()
    site = Website(
        owner_id=user.id, site_number=1000 + _counter[0], title=f"{username} draft",
        content_md="body", customisation={}, category=category,
        tags=tags or [], classification_pending=pending,
    )
    if published:
        site.is_published = True
        site.published_title = f"{username} public"
        site.published_content_md = "body"
        site.published_customisation = {}
        site.published_at = BASE_TIME
    db.session.add(site)
    db.session.commit()
    return site


def add_activity(site, summary, minutes, generic=False):
    a = Activity(website_id=site.id, summary=summary, is_generic=generic,
                 created_at=BASE_TIME + timedelta(minutes=minutes))
    db.session.add(a)
    db.session.commit()
    return a


def fresh_client(app):
    g.pop("_login_user", None)  # fixture app context leaks the cached user
    return app.test_client()


def login(app, username):
    from werkzeug.security import generate_password_hash
    User.query.filter_by(username=username).one().password_hash = generate_password_hash(PASSWORD)
    db.session.commit()
    client = fresh_client(app)
    resp = client.post("/login", data={"username": username, "password": PASSWORD})
    assert resp.status_code == 302
    return client


def anonymous(app):
    return fresh_client(app)


def page_urls():
    return (["/", "/whats-new", "/tag/cars", "/login", "/register"]
            + [f"/neighbourhood/{k}" for k in NEIGHBOURHOOD_KEYS])


# ---- page availability ----

def test_nine_neighbourhoods():
    assert len(NEIGHBOURHOOD_KEYS) == 9


def test_pages_ok_anonymous(app):
    make_site("a", tags=["cars"])
    client = anonymous(app)
    for url in page_urls():
        assert client.get(url).status_code == 200, url


def test_pages_ok_authenticated(app):
    make_site("a", tags=["cars"])
    make_site("b")
    client = login(app, "b")
    for url in page_urls() + ["/dashboard"]:
        expected = 302 if url in ("/login", "/register") else 200  # already signed in
        assert client.get(url).status_code == expected, url


def test_unknown_neighbourhood_404(app):
    assert anonymous(app).get("/neighbourhood/Nowhere").status_code == 404


def test_neighbourhood_lists_only_published_in_that_neighbourhood(app):
    make_site("carfan", category="QuarterMile")
    make_site("hidden", published=False, category="QuarterMile")
    make_site("gamer", category="PwnagePlaza")
    body = anonymous(app).get("/neighbourhood/QuarterMile").get_data(as_text=True)
    assert "carfan public" in body
    assert "gamer public" not in body
    assert "hidden" not in body


def test_tag_page_lists_matching_published_only(app):
    make_site("tagged", tags=["Classic  Cars"])
    make_site("draft", published=False, tags=["classic cars"])
    make_site("other", tags=["cats"])
    body = anonymous(app).get("/tag/classic cars").get_data(as_text=True)
    assert "tagged public" in body
    assert "other public" not in body
    assert "draft" not in body


# ---- What's New ----

def test_whats_new_empty(app):
    assert "Nothing new yet" in anonymous(app).get("/whats-new").get_data(as_text=True)


def test_whats_new_newest_first(app):
    site = make_site("a")
    add_activity(site, "Oldest update", 1)
    add_activity(site, "Newest update", 30)
    add_activity(site, "Middle update", 10)
    body = anonymous(app).get("/whats-new").get_data(as_text=True)
    assert body.index("Newest update") < body.index("Middle update") < body.index("Oldest update")


def test_whats_new_hides_unpublished_sites(app):
    live, gone = make_site("live"), make_site("gone", published=False)
    add_activity(live, "Visible update", 1)
    add_activity(gone, "Secret update", 2)
    body = anonymous(app).get("/whats-new").get_data(as_text=True)
    assert "Visible update" in body
    assert "Secret update" not in body


def test_whats_new_shows_generic_summary(app):
    site = make_site("a")
    add_activity(site, "Published an update.", 1, generic=True)
    assert "Published an update." in anonymous(app).get("/whats-new").get_data(as_text=True)


def test_whats_new_pagination(app):
    site = make_site("a")
    total = WHATS_NEW_PAGE_SIZE + 3
    for i in range(total):
        add_activity(site, f"Entry number {i:03d}.", i)
    client = anonymous(app)
    first = client.get("/whats-new").get_data(as_text=True)
    assert f"Entry number {total - 1:03d}." in first
    assert "Entry number 000." not in first
    assert f"Page 1 of 2 ({total} updates" in first
    second = client.get("/whats-new?page=2").get_data(as_text=True)
    assert "Entry number 000." in second
    assert f"Entry number {total - 1:03d}." not in second
    # out-of-range and junk page values clamp rather than fail
    assert "Page 2 of 2" in client.get("/whats-new?page=99").get_data(as_text=True)
    assert "Page 1 of 2" in client.get("/whats-new?page=-4").get_data(as_text=True)
    assert client.get("/whats-new?page=abc").status_code == 200


# ---- dashboard ----

def test_dashboard_requires_login(app):
    resp = anonymous(app).get("/dashboard")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_dashboard_unclaimed_user(app):
    db.session.add(User(username="newbie", password_hash="x"))
    db.session.commit()
    resp = login(app, "newbie").get("/dashboard")
    assert resp.status_code == 200
    assert "not claimed a Homestead" in resp.get_data(as_text=True)


def test_dashboard_draft_site(app):
    make_site("drafty", published=False)
    body = login(app, "drafty").get("/dashboard").get_data(as_text=True)
    assert "Draft" in body


def test_dashboard_published_with_pending_request_and_watch(app):
    me = make_site("me", tags=["cars"])
    other = make_site("other", tags=["cars"])
    friendships.request_friendship(other, me)
    make_site("twin", tags=["cars"])
    body = login(app, "me").get("/dashboard").get_data(as_text=True)
    assert "<strong>Published</strong>" in body
    assert "Neighbour Requests (1)" in body
    assert "other public" in body and "Accept" in body
    assert 'id="neighbourhood-watch"' in body
    assert "twin public" in body


def test_dashboard_classification_pending_shows_retry(app):
    make_site("slow", pending=True)
    body = login(app, "slow").get("/dashboard").get_data(as_text=True)
    assert "Ask the Directory to Look Again" in body


def test_dashboard_unpublished_pending_has_no_retry(app):
    site = make_site("hid", pending=True)
    site.is_published = False
    db.session.commit()
    body = login(app, "hid").get("/dashboard").get_data(as_text=True)
    assert "Unpublished" in body
    assert "Ask the Directory to Look Again" not in body


def test_landing_has_neighbourhood_watch_for_member(app):
    make_site("me", tags=["cars"])
    make_site("twin", tags=["cars"])
    resp = login(app, "me").get("/")
    assert resp.status_code == 200
