"""Property 4: banner preview is side-effect free.

**Validates: Requirements 3.3, 3.4, 3.5**
"""
from flask import g
from hypothesis import HealthCheck, given, settings, strategies as st
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Activity, User, Website
from app.services import bannerswap, customisation

SETTINGS = settings(
    max_examples=60, deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

PASSWORD = "correct-horse-battery"

_text = st.text(max_size=80)
swatches = st.sampled_from(bannerswap.BANNER_SWATCHES)

valid_fields = {
    "banner_title": st.text(
        st.characters(whitelist_categories=("L", "N")), min_size=1, max_size=40
    ),
    "banner_colour_bg": swatches,
    "banner_colour_text": swatches,
    "banner_background": st.sampled_from(customisation.OPTIONS["background"]),
    "banner_font": st.sampled_from(customisation.OPTIONS["font"]),
    "banner_icon": st.sampled_from(bannerswap.ICON_OPTIONS),
    "banner_layout": st.sampled_from(bannerswap.LAYOUTS),
    "banner_cta": st.sampled_from(bannerswap.CTA_OPTIONS),
    "tagline": st.text(st.characters(whitelist_categories=("L", "N", "Zs")), max_size=60),
    "bannerswap_enabled": st.just("on"),
    "bannerswap_auto_tagline": st.just("on"),
}
# Each field is absent, valid, or arbitrary junk, so payloads are valid or invalid.
payloads = st.fixed_dictionaries(
    {},
    optional={
        name: st.one_of(strategy, _text, st.just("x" * 200), st.just("a\x00b"))
        for name, strategy in valid_fields.items()
    },
)
valid_payloads = st.fixed_dictionaries(
    {name: strategy for name, strategy in valid_fields.items()
     if name not in ("bannerswap_enabled", "bannerswap_auto_tagline")}
)


def _state(site):
    return (
        site.bannerswap_enabled, site.banner_config, site.bannerswap_auto_tagline,
        site.tagline_source, site.stored_tagline,
    )


def _snapshot():
    site = Website.query.filter_by(site_number=_snapshot.number).one()
    return (
        _state(site),
        sorted((w.id, w.visitor_count) for w in Website.query.all()),
        sorted(a.id for a in Activity.query.all()),
    )


def _setup(client):
    users = []
    for name in ("owner", "other"):
        user = User(username=name, password_hash=generate_password_hash(PASSWORD))
        db.session.add(user)
        users.append(user)
    db.session.commit()
    g.pop("_login_user", None)
    assert client.post("/login", data={"username": "owner", "password": PASSWORD}).status_code == 302
    assert client.post("/homestead/claim", data={"neighbourhood": "ObscurityDept"}).status_code == 302

    site = User.query.filter_by(username="owner").one().website
    site.bannerswap_enabled = True
    site.bannerswap_auto_tagline = True
    site.banner_config = {
        "title": "Saved", "colour_bg": bannerswap.BANNER_SWATCHES[0],
        "colour_text": bannerswap.BANNER_SWATCHES[-1],
        "background": customisation.OPTIONS["background"][0],
        "font": customisation.OPTIONS["font"][0], "icon": "none",
        "layout": "classic", "cta": "GO!",
    }
    site.tagline_source = bannerswap.TAGLINE_SOURCE_CUSTOM
    site.stored_tagline = "Saved tagline"
    site.visitor_count = 41
    db.session.commit()
    _snapshot.number = site.site_number

    other = Website(owner_id=users[1].id, title="Other", category="ObscurityDept",
                    site_number=1000 if site.site_number != 1000 else 1001,
                    visitor_count=7)
    db.session.add(other)
    db.session.commit()
    if Activity.query.count() == 0:
        db.session.add(Activity(website_id=other.id, summary="Seeded"))
        db.session.commit()


@SETTINGS
@given(data=st.data())
def test_preview_never_changes_state(app, data):
    client = app.test_client()
    if not hasattr(test_preview_never_changes_state, "_app") or \
            test_preview_never_changes_state._app is not app:
        test_preview_never_changes_state._app = app
        _setup(client)
    else:
        g.pop("_login_user", None)
        client.post("/login", data={"username": "owner", "password": PASSWORD})

    payload = data.draw(st.one_of(payloads, valid_payloads), label="payload")
    if data.draw(st.booleans(), label="reset"):
        payload["reset_tagline"] = "1"

    before = _snapshot()
    response = client.post("/homestead/bannerswap/preview", data=payload)
    db.session.expire_all()
    after = _snapshot()

    assert response.status_code in (200, 400)
    assert before == after
