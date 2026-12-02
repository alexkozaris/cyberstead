"""Editor flow: claim, save, publish, ownership, unpublish, Activity rules."""
from app.extensions import db
from app.models import Activity, User, Website

PASSWORD = "correct-horse-battery"


def make_user(username):
    from werkzeug.security import generate_password_hash

    user = User(username=username, password_hash=generate_password_hash(PASSWORD))
    db.session.add(user)
    db.session.commit()
    return user


def login_as(client, username):
    from flask import g

    # The fixture's app context is reused by test-client requests, so Flask-Login's
    # cached user on ``g`` would leak between clients. Clear it.
    g.pop("_login_user", None)
    resp = client.post("/login", data={"username": username, "password": PASSWORD})
    assert resp.status_code == 302


def claimed(client, username):
    make_user(username)
    login_as(client, username)
    assert client.post("/homestead/claim", data={"neighbourhood": "ObscurityDept"}).status_code == 302
    return User.query.filter_by(username=username).one().website


def as_visitor(client):
    """Fetch a page as an anonymous visitor (clears the leaked cached user)."""
    from flask import g

    g.pop("_login_user", None)
    return client


def public_url(site):
    return f"/{site.category}/{site.site_number}/"


def form(title="My Page", body="Hello world", font="Times New Roman", **extra):
    """A complete editor form with valid default customisation."""
    from app.services import customisation

    d = customisation.default_customisation()
    data = {
        "title": title,
        "content_md": body,
        "background": d["background"],
        "font": font,
        "banner": d["banner"],
        "divider": d["divider"],
        "counter": d["counter"],
        "marquee": "",
        "webring_panel": "on",
    }
    for key, value in d["colours"].items():
        data[f"colour_{key}"] = value
    data.update(extra)
    return data


def test_claim_creates_one_homestead(client):
    make_user("alice")
    login_as(client, "alice")
    assert client.post("/homestead/claim", data={"neighbourhood": "ObscurityDept"}).status_code == 302
    assert Website.query.count() == 1
    # Claiming again does not create a second one.
    client.post("/homestead/claim", data={"neighbourhood": "ObscurityDept"})
    assert Website.query.count() == 1
    assert client.get("/homestead/edit").status_code == 200


def test_anonymous_is_redirected_to_login(client):
    for path in ("/homestead/edit", "/homestead/claim"):
        resp = client.get(path)
        assert resp.status_code == 302
        assert "login" in resp.headers["Location"]
    assert client.post("/homestead/publish", data=form()).status_code == 302
    assert Website.query.count() == 0


def test_save_without_publishing_keeps_page_private(client):
    site = claimed(client, "alice")
    resp = client.post("/homestead/save", data=form(body="Secret draft"))
    assert resp.status_code == 302
    assert site.content_md == "Secret draft"
    assert site.is_published is False
    assert Activity.query.count() == 0
    visitor = as_visitor(client.application.test_client())
    assert visitor.get(public_url(site)).status_code == 404


def test_publish_makes_page_public(client):
    site = claimed(client, "alice")
    resp = client.post("/homestead/publish", data=form(body="Hello **world**"))
    assert resp.status_code == 302
    assert site.is_published is True
    page = client.get(public_url(site))
    assert page.status_code == 200
    assert "<strong>world</strong>" in page.get_data(as_text=True)


def test_publish_requires_title(client):
    site = claimed(client, "alice")
    resp = client.post("/homestead/publish", data=form(title=""))
    assert resp.status_code == 400
    assert site.is_published is False
    assert Activity.query.count() == 0


def test_user_cannot_touch_another_users_homestead(client, app):
    site_a = claimed(client, "alice")
    client.post("/homestead/publish", data=form("Alice Page", "Alice body"))
    site_a_id = site_a.id

    make_user("bob")
    bob_client = app.test_client()
    login_as(bob_client, "bob")
    # Bob has no Homestead: every editor route sends him to claim, never to Alice's.
    for path in ("/homestead/save", "/homestead/publish", "/homestead/unpublish"):
        resp = bob_client.post(
            path, data=form("Hacked", "Hacked body", website_id=site_a_id, id=site_a_id),
            query_string={"website_id": site_a_id, "id": site_a_id},
        )
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/homestead/claim")

    # After claiming, Bob's actions still only affect Bob's own site.
    assert bob_client.post("/homestead/claim", data={"neighbourhood": "ObscurityDept"}).status_code == 302
    bob_client.post(
        "/homestead/publish",
        data=form("Bob Page", "Bob body", website_id=site_a_id),
        query_string={"website_id": site_a_id},
    )
    bob_client.post("/homestead/unpublish", data={"website_id": site_a_id})

    alice = db.session.get(Website, site_a_id)
    assert alice.title == "Alice Page"
    assert alice.content_md == "Alice body"
    assert alice.published_content_md == "Alice body"
    assert alice.is_published is True
    bob = User.query.filter_by(username="bob").one().website
    assert bob.id != alice.id
    assert bob.title == "Bob Page"


def test_unpublish_hides_page_from_others(client, app):
    site = claimed(client, "alice")
    client.post("/homestead/publish", data=form())
    anon = app.test_client()
    assert as_visitor(anon).get(public_url(site)).status_code == 200

    login_as(client, "alice")  # visitor request cleared the cached user
    assert client.post("/homestead/unpublish").status_code == 302
    assert site.is_published is False
    assert as_visitor(anon).get(public_url(site)).status_code == 404


def test_first_publish_creates_exactly_one_generic_activity(client):
    site = claimed(client, "alice")
    client.post("/homestead/publish", data=form())
    activities = Activity.query.filter_by(website_id=site.id).all()
    assert len(activities) == 1
    assert activities[0].is_generic is True


def test_customisation_only_publish_creates_no_activity(client):
    site = claimed(client, "alice")
    client.post("/homestead/publish", data=form())
    assert Activity.query.count() == 1

    from app.services import customisation

    new_font = next(f for f in customisation.OPTIONS["font"] if f != "Times New Roman")
    resp = client.post("/homestead/publish", data=form(font=new_font))
    assert resp.status_code == 302
    assert site.published_customisation["font"] == new_font
    assert Activity.query.count() == 1

    # A substantive change adds exactly one more.
    client.post("/homestead/publish", data=form(body="Brand new text", font=new_font))
    assert Activity.query.count() == 2
