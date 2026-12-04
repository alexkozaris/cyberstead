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


# --- BannerSwap editor routes ---------------------------------------------

BANNERSWAP_URL = "/homestead/bannerswap"


def bannerswap_form(**extra):
    """A complete, valid BannerSwap form (participation on)."""
    from app.services import bannerswap, customisation

    data = {
        "bannerswap_enabled": "on",
        "banner_title": "Tony's Turbo Garage",
        "banner_colour_bg": bannerswap.BANNER_SWATCHES[0],
        "banner_colour_text": bannerswap.BANNER_SWATCHES[-1],
        "banner_background": customisation.OPTIONS["background"][0],
        "banner_font": customisation.OPTIONS["font"][0],
        "banner_icon": "none",
        "banner_layout": bannerswap.LAYOUTS[0],
        "banner_cta": "GO!",
        "tagline": "",
    }
    data.update(extra)
    return data


def test_bannerswap_opt_in_saves_settings(client):
    site = claimed(client, "alice")
    assert site.bannerswap_enabled is False
    resp = client.post(
        BANNERSWAP_URL,
        data=bannerswap_form(bannerswap_auto_tagline="on", tagline="Turbo talk!"),
    )
    assert resp.status_code == 302
    assert site.bannerswap_enabled is True
    assert site.bannerswap_auto_tagline is True
    assert site.banner_config["title"] == "Tony's Turbo Garage"
    assert site.banner_config["cta"] == "GO!"
    assert site.stored_tagline == "Turbo talk!"
    assert site.tagline_source == "custom"


def test_bannerswap_opt_out_clears_participation(client):
    site = claimed(client, "alice")
    client.post(BANNERSWAP_URL, data=bannerswap_form())
    assert site.bannerswap_enabled is True

    data = bannerswap_form()
    del data["bannerswap_enabled"]
    assert client.post(BANNERSWAP_URL, data=data).status_code == 302
    assert site.bannerswap_enabled is False


def test_bannerswap_requires_csrf_token(tmp_path):
    import re

    from flask import g

    from app import create_app
    from app.routes.editor import _claim_website
    from config import TestConfig

    class _Csrf(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'csrf.db'}"
        WTF_CSRF_ENABLED = True

    flask_app = create_app(_Csrf)
    with flask_app.app_context():
        db.create_all()
        user = make_user("alice")
        site = _claim_website(user, "ObscurityDept")
        c = flask_app.test_client()
        page = c.get("/login").get_data(as_text=True)
        token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
        resp = c.post("/login", data={"username": "alice", "password": PASSWORD,
                                      "csrf_token": token})
        assert resp.status_code == 302
        g.pop("_login_user", None)

        resp = c.post(BANNERSWAP_URL, data=bannerswap_form())
        assert resp.status_code in (400, 403)
        assert site.bannerswap_enabled is False
        assert site.banner_config is None
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def test_bannerswap_anonymous_is_redirected_and_changes_nothing(client):
    site = claimed(client, "alice")
    visitor = as_visitor(client.application.test_client())
    resp = visitor.post(BANNERSWAP_URL, data=bannerswap_form())
    assert resp.status_code == 302
    assert "login" in resp.headers["Location"]
    assert site.bannerswap_enabled is False


def test_bannerswap_rejects_colour_outside_swatches(client):
    site = claimed(client, "alice")
    resp = client.post(BANNERSWAP_URL, data=bannerswap_form(banner_colour_bg="#123456"))
    assert resp.status_code == 400
    assert site.bannerswap_enabled is False
    assert site.banner_config is None


def test_bannerswap_rejects_unsupported_cta(client):
    site = claimed(client, "alice")
    resp = client.post(
        BANNERSWAP_URL, data=bannerswap_form(banner_cta="BUY NOW!", tagline="Nope"),
    )
    assert resp.status_code == 400
    # Nothing is persisted on rejection, including participation and tagline.
    assert site.bannerswap_enabled is False
    assert site.banner_config is None
    assert site.stored_tagline == ""
    assert site.tagline_source == "default"


def test_bannerswap_rejection_keeps_existing_settings(client):
    site = claimed(client, "alice")
    client.post(BANNERSWAP_URL, data=bannerswap_form())
    before = dict(site.banner_config)
    resp = client.post(BANNERSWAP_URL, data=bannerswap_form(banner_cta="bogus"))
    assert resp.status_code == 400
    assert site.banner_config == before
    assert site.bannerswap_enabled is True


def test_bannerswap_reset_tagline(client):
    site = claimed(client, "alice")
    client.post(BANNERSWAP_URL, data=bannerswap_form(tagline="Vroom vroom"))
    assert site.tagline_source == "custom"
    assert site.stored_tagline == "Vroom vroom"

    resp = client.post(
        BANNERSWAP_URL, data=bannerswap_form(tagline="Vroom vroom", reset_tagline="1"),
    )
    assert resp.status_code == 302
    assert site.tagline_source == "default"
    assert site.stored_tagline == ""


def test_bannerswap_empty_tagline_is_valid(client):
    site = claimed(client, "alice")
    # From a fresh site the empty tagline equals the stored one: no change.
    assert client.post(BANNERSWAP_URL, data=bannerswap_form(tagline="")).status_code == 302
    assert site.stored_tagline == ""
    assert site.tagline_source == "default"

    # Over an existing custom tagline it stores an empty custom tagline.
    client.post(BANNERSWAP_URL, data=bannerswap_form(tagline="Something"))
    assert client.post(BANNERSWAP_URL, data=bannerswap_form(tagline="")).status_code == 302
    assert site.stored_tagline == ""
    assert site.tagline_source == "custom"


# --- BannerSwap settings page ---------------------------------------------

def test_bannerswap_page_requires_login(client):
    claimed(client, "alice")
    resp = as_visitor(client.application.test_client()).get(BANNERSWAP_URL)
    assert resp.status_code == 302
    assert "login" in resp.headers["Location"]


def test_bannerswap_page_without_website_redirects_to_claim(client):
    make_user("alice")
    login_as(client, "alice")
    resp = client.get(BANNERSWAP_URL)
    assert resp.status_code == 302
    assert "/homestead/claim" in resp.headers["Location"]


def test_bannerswap_page_shows_form_and_preview_on_load(client):
    claimed(client, "alice")
    body = client.get(BANNERSWAP_URL).get_data(as_text=True)
    assert 'id="bannerswap-form"' in body
    assert "banner-make-it-worse" in body
    assert "No advertisers. Just neighbours." in body
    assert 'name="reset_tagline"' in body
    assert "/homestead/edit" in body
    # The preview iframe points at the preview route, so it renders on load.
    assert 'src="/homestead/bannerswap/preview"' in body


def test_bannerswap_preview_get_renders_saved_banner(client):
    claimed(client, "alice")
    client.post(BANNERSWAP_URL, data=bannerswap_form(tagline="Turbo talk!"))
    resp = client.get("/homestead/bannerswap/preview")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "bannerswap-banner" in body
    assert "Turbo talk!" in body
    assert "Tony&#39;s Turbo Garage" in body or "Tony's Turbo Garage" in body


def test_bannerswap_preview_get_requires_login(client):
    resp = as_visitor(client.application.test_client()).get("/homestead/bannerswap/preview")
    assert resp.status_code == 302


def test_edit_page_links_to_bannerswap_but_has_no_form(client):
    claimed(client, "alice")
    body = client.get("/homestead/edit").get_data(as_text=True)
    assert "BannerSwap settings" in body
    assert 'href="/homestead/bannerswap"' in body
    assert 'id="bannerswap-form"' not in body
    assert "banner-make-it-worse" not in body


def test_edit_page_has_no_webring_checkbox(client):
    claimed(client, "alice")
    body = client.get("/homestead/edit").get_data(as_text=True)
    assert 'name="webring_panel"' not in body


def test_bannerswap_success_redirects_to_settings_page(client):
    claimed(client, "alice")
    resp = client.post(BANNERSWAP_URL, data=bannerswap_form())
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith(BANNERSWAP_URL)


def test_bannerswap_validation_failure_rerenders_settings_page(client):
    claimed(client, "alice")
    resp = client.post(BANNERSWAP_URL, data=bannerswap_form(banner_cta="bogus"))
    assert resp.status_code == 400
    body = resp.get_data(as_text=True)
    assert 'id="bannerswap-form"' in body
    assert 'id="editor-form"' not in body
    assert 'role="alert"' in body
