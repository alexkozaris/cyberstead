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


# ---------------------------------------------------------------------------
# BannerSwap on the public page
# ---------------------------------------------------------------------------


def _participant(username, site_number, tags=("classic cars",), category="QuarterMile",
                 cta=None):
    from app.services import bannerswap

    site = make_site(username, site_number, category=category)
    site.bannerswap_enabled = True
    site.tags = list(tags)
    if cta is not None:
        config = bannerswap.derive_defaults(site)
        config["colour_bg"] = bannerswap.BANNER_SWATCHES[0]
        config["colour_text"] = bannerswap.BANNER_SWATCHES[-1]
        config["cta"] = cta
        clean, errors = bannerswap.validate_config(config)
        assert not errors
        site.banner_config = clean
    db.session.commit()
    return site


@pytest.fixture
def draw(monkeypatch):
    """Control the module-level ``random`` that bannerswap.select_banner defaults to."""
    from app.services import bannerswap

    state = {"value": 0.5, "choices_calls": 0}

    def fake_random():
        return state["value"]

    def fake_choices(population, weights):
        state["choices_calls"] += 1
        return [population[0]]

    monkeypatch.setattr(bannerswap.random, "random", fake_random)
    monkeypatch.setattr(bannerswap.random, "choices", fake_choices)
    return state


def test_banner_absent_for_non_participant(client, draw):
    host = make_site("alice", 2001)
    _participant("bob", 2002)
    body = client.get(url(host)).get_data(as_text=True)
    assert "bannerswap" not in body


def test_banner_absent_for_unpublished_draft_of_participant(client, draw):
    host = make_site("alice", 2003, published=False)
    host.bannerswap_enabled = True
    host.tags = ["classic cars"]
    db.session.commit()
    _participant("bob", 2004)
    login_as(client, "alice")

    resp = client.get(url(host))
    assert resp.status_code == 200
    assert "bannerswap" not in resp.get_data(as_text=True)


def test_banner_follows_webring_panel_in_footer(client, draw):
    from app.services import webrings
    host = _participant("alice", 2005)
    other = _participant("bob", 2006)
    ring_row = webrings.create_community(host, "Footer Ring", "A ring for the footer test.")
    membership = webrings.invite(ring_row, host, other)
    webrings.respond(membership.id, other, "accept")
    body = client.get(url(host)).get_data(as_text=True)
    ring = body.index('class="webring-section"')
    banner = body.index('class="bannerswap-wrap"')
    footer = body.index('class="cyberstead-footer"')
    assert footer < ring < banner


def test_banner_shows_cta_for_advertised_site(client, draw):
    host = _participant("alice", 2007)
    _participant("bob", 2008, cta="GO!")

    body = client.get(url(host)).get_data(as_text=True)
    assert 'class="bannerswap-banner' in body
    assert "bannerswap-house" not in body
    assert "bannerswap-cta" in body
    assert ">GO!<" in body
    assert "/QuarterMile/2008/" in body


def test_banner_omits_cta_when_none(client, draw):
    host = _participant("alice", 2009)
    _participant("bob", 2010, cta="none")

    body = client.get(url(host)).get_data(as_text=True)
    assert 'class="bannerswap-banner' in body
    assert "bannerswap-house" not in body
    assert "bannerswap-cta" not in body


def test_house_banner_links_to_portal_landing_page(client, draw):
    host = _participant("alice", 2011)
    _participant("bob", 2012)
    draw["value"] = 0.0  # below the 20% threshold

    body = client.get(url(host)).get_data(as_text=True)
    assert "bannerswap-house" in body
    assert 'class="bannerswap-banner bannerswap-house" href="/"' in body
    assert draw["choices_calls"] == 0


def test_house_banner_when_no_candidate_scores_above_zero(client, draw):
    host = _participant("alice", 2013, tags=("classic cars",), category="QuarterMile")
    # No shared tags and a different Neighbourhood: score is zero.
    _participant("bob", 2014, tags=("stamp collecting",), category="DustyAttic")

    body = client.get(url(host)).get_data(as_text=True)
    assert "bannerswap-house" in body
    assert draw["choices_calls"] == 0


def test_house_banner_when_host_has_no_other_participants(client, draw):
    host = _participant("alice", 2015)
    body = client.get(url(host)).get_data(as_text=True)
    assert "bannerswap-house" in body


def test_bannerswap_explainer_counts_published_participants(client):
    for name, number, published, enabled in [
        ("pa", 3101, True, True),
        ("pb", 3102, True, True),
        ("pc", 3103, True, False),
        ("pd", 3104, False, True),
    ]:
        site = make_site(name, number, published=published)
        site.bannerswap_enabled = enabled
    db.session.commit()
    resp = client.get("/bannerswap")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "No advertisers. Just neighbours." in body or "NO ADVERTISERS. JUST NEIGHBOURS." in body
    assert "Participating Homesteads: <strong>2</strong>" in body
    assert 'href="/bannerswap"' in body
