"""Property 11: BannerSwap operations never call Bedrock.

**Validates: Requirements 4.12, 5.9**
"""
import random

from hypothesis import HealthCheck, given, settings, strategies as st

from app.extensions import db
from app.models import Activity, Friendship, User, Website
from app.services import bannerswap, customisation
from tests.conftest import StubBedrock

SETTINGS = settings(
    max_examples=40, deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)

TAG_POOL = ["classic cars", "astronomy", "retro gaming", "cats", "heavy metal"]
CATEGORIES = ["QuarterMile", "SiliconSwamp", "MoshPit", "ObscurityDept"]

swatches = st.sampled_from(bannerswap.BANNER_SWATCHES)
form_payloads = st.fixed_dictionaries(
    {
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
    },
    optional={"reset_tagline": st.just("1")},
)
# Sometimes junk, so invalid submissions are covered too.
payload_strategy = st.one_of(form_payloads, st.dictionaries(st.text(max_size=8), st.text(max_size=20), max_size=4))

operations = st.lists(
    st.one_of(
        st.tuples(st.just("save"), payload_strategy),
        st.tuples(st.just("preview"), payload_strategy),
        st.tuples(st.just("select"), st.integers(min_value=0, max_value=10_000)),
        st.tuples(st.just("render"), st.booleans()),
    ),
    min_size=1,
    max_size=8,
)

candidate_spec = st.fixed_dictionaries({
    "tags": st.lists(st.sampled_from(TAG_POOL), max_size=3, unique=True),
    "category": st.sampled_from(CATEGORIES),
    "published": st.booleans(),
    "enabled": st.booleans(),
})


def _reset():
    for model in (Activity, Friendship, Website, User):
        db.session.query(model).delete()
    db.session.commit()


def _make(n, spec, enabled=None, published=None):
    user = User(username=f"user{n}", password_hash="x")
    site = Website(
        owner=user,
        site_number=1000 + n,
        title=f"Site {n}",
        category=spec["category"],
        tags=spec["tags"],
        is_published=spec["published"] if published is None else published,
        published_title=f"Site {n}",
        published_content_md="hello",
        published_customisation={},
        bannerswap_enabled=spec["enabled"] if enabled is None else enabled,
    )
    db.session.add_all([user, site])
    db.session.commit()
    return site


def _login(client, user_id):
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user_id)
        sess["_fresh"] = True


@SETTINGS
@given(host_spec=candidate_spec, others=st.lists(candidate_spec, max_size=5), ops=operations)
def test_banner_operations_never_call_bedrock(app, host_spec, others, ops):
    _reset()
    stub = StubBedrock()
    app.config.update(
        AI_ENABLED=True,
        BEDROCK_MODEL_ID="test-model",
        BEDROCK_CLIENT_FACTORY=lambda: stub,
    )
    client = app.test_client()
    host = _make(0, host_spec, enabled=True, published=True)
    others_sites = [_make(i, spec) for i, spec in enumerate(others, start=1)]
    host_id, owner_id = host.id, host.owner_id
    url = f"/{host.category}/{host.site_number}/"
    _login(client, owner_id)

    for op, arg in ops:
        if op == "save":
            client.post("/homestead/bannerswap", data=arg)
        elif op == "preview":
            client.post("/homestead/bannerswap/preview", data=arg)
        elif op == "select":
            db.session.expire_all()
            site = db.session.get(Website, host_id)
            candidates = Website.query.filter(Website.id != host_id).all()
            bannerswap.select_banner(site, candidates, random.Random(arg))
        else:  # render, as owner (logged in) or as an anonymous visitor
            visitor = client if arg else app.test_client()
            assert visitor.get(url).status_code == 200

    assert others_sites is not None
    assert stub.call_count == 0
    assert stub.calls == []
