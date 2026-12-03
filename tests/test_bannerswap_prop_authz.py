"""Property 6: unauthorized or unowned submissions change nothing.

**Validates: Requirements 1.6, 1.7**
"""
from flask import g
from hypothesis import HealthCheck, given, settings, strategies as st
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import User, Website, generate_site_number
from app.services import bannerswap, customisation

PASSWORD = "correct-horse-battery"
SETTINGS = settings(
    max_examples=40, deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

COLUMNS = (
    "bannerswap_enabled", "banner_config", "bannerswap_auto_tagline",
    "tagline_source", "stored_tagline", "title", "content_md", "category",
    "site_number", "owner_id", "is_published", "customisation", "visitor_count",
)

_text = st.text(
    st.characters(blacklist_categories=("Cc", "Cs")), max_size=70
)
maybe_on = st.sampled_from(["on", ""])

payloads = st.fixed_dictionaries(
    {
        "banner_title": st.one_of(st.sampled_from(["Hello", "Tony's Turbo"]), _text),
        "banner_colour_bg": st.sampled_from(bannerswap.BANNER_SWATCHES + ("#123456", "")),
        "banner_colour_text": st.sampled_from(bannerswap.BANNER_SWATCHES + ("nope",)),
        "banner_background": st.sampled_from(list(customisation.OPTIONS["background"]) + ["bad"]),
        "banner_font": st.sampled_from(list(customisation.OPTIONS["font"]) + ["bad"]),
        "banner_icon": st.sampled_from(list(bannerswap.ICON_OPTIONS) + ["bad"]),
        "banner_layout": st.sampled_from(list(bannerswap.LAYOUTS) + ["bad"]),
        "banner_cta": st.sampled_from(list(bannerswap.CTA_OPTIONS) + ["bad"]),
        "tagline": _text,
    },
    optional={
        "bannerswap_enabled": maybe_on,
        "bannerswap_auto_tagline": maybe_on,
        "reset_tagline": st.sampled_from(["1", "0"]),
        # Attempts to point the save at someone else's Homestead.
        "website_id": st.integers(1, 5).map(str),
        "id": st.integers(1, 5).map(str),
        "owner_id": st.integers(1, 5).map(str),
        "site_number": st.integers(1, 99999999).map(str),
        "category": st.sampled_from(["QuarterMile", "MoshPit"]),
    },
)


def _snapshot(site):
    return {name: getattr(site, name) for name in COLUMNS}


def _all_snapshots():
    db.session.expire_all()
    return {w.id: _snapshot(w) for w in Website.query.order_by(Website.id).all()}


def _make_site(username, category):
    user = User(username=username, password_hash=generate_password_hash(PASSWORD))
    db.session.add(user)
    db.session.commit()
    site = Website(
        owner_id=user.id,
        site_number=generate_site_number(),
        title=f"{username} page",
        content_md="body",
        customisation=customisation.default_customisation(),
        category=category,
        tags=[],
    )
    db.session.add(site)
    db.session.commit()
    return user, site


def _fresh_client(app):
    g.pop("_login_user", None)
    return app.test_client()


@SETTINGS
@given(data=payloads)
def test_anonymous_submission_redirects_and_changes_nothing(app, data):
    _make_site_once(app)
    before = _all_snapshots()
    client = _fresh_client(app)

    resp = client.post("/homestead/bannerswap", data=data)

    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]
    assert _all_snapshots() == before


@SETTINGS
@given(data=payloads)
def test_authenticated_submission_only_touches_own_website(app, data):
    _make_site_once(app)
    me = User.query.filter_by(username="alice").one()
    mine_id = me.website.id
    before = _all_snapshots()
    client = _fresh_client(app)
    resp = client.post("/login", data={"username": "alice", "password": PASSWORD})
    assert resp.status_code == 302

    resp = client.post("/homestead/bannerswap", data=data)

    assert resp.status_code in (302, 400)
    after = _all_snapshots()
    assert set(after) == set(before)
    for site_id, snap in before.items():
        if site_id != mine_id:
            assert after[site_id] == snap
    # Identity fields on the caller's own row are never changed by the payload.
    for name in ("owner_id", "site_number", "category", "title", "content_md"):
        assert after[mine_id][name] == before[mine_id][name]
    if resp.status_code == 400:
        assert after[mine_id] == before[mine_id]
    g.pop("_login_user", None)


def _make_site_once(app):
    """Create alice, bob and carol (idempotent across Hypothesis examples)."""
    if User.query.filter_by(username="alice").first() is None:
        _make_site("alice", "ObscurityDept")
        _make_site("bob", "QuarterMile")
        _, carol = _make_site("carol", "MoshPit")
        carol.bannerswap_enabled = True
        carol.stored_tagline = "Carol's tagline"
        carol.tagline_source = "custom"
        db.session.commit()
