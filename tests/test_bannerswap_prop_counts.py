"""Property 17: banner display never changes visitor counts.

**Validates: Requirements 7.1, 7.5**
"""
import random

from flask import g, template_rendered
from hypothesis import HealthCheck, given, settings, strategies as st

from app.extensions import db
from app.models import Activity, Friendship, User, Website

SETTINGS = settings(
    max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)

TAG_POOL = ["classic cars", "astronomy", "retro gaming", "cats", "heavy metal"]
CATEGORIES = ["QuarterMile", "SiliconSwamp", "MoshPit", "ObscurityDept"]


class FixedRandom:
    """Random_Source with a fixed draw and a fixed weighted-pick index."""

    def __init__(self, draw, pick):
        self.draw = draw
        self.pick = pick

    def random(self):
        return self.draw

    def choices(self, population, weights):
        return [population[self.pick % len(population)]]


candidate_spec = st.fixed_dictionaries({
    "tags": st.lists(st.sampled_from(TAG_POOL), max_size=3, unique=True),
    "category": st.sampled_from(CATEGORIES),
    "published": st.booleans(),
    "enabled": st.booleans(),
    "count": st.integers(min_value=0, max_value=500),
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
        visitor_count=spec["count"],
    )
    db.session.add_all([user, site])
    db.session.commit()
    return site


def _login(client, user_id):
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user_id)
        sess["_fresh"] = True


@SETTINGS
@given(
    host_spec=candidate_spec,
    others=st.lists(candidate_spec, max_size=5),
    draw=st.one_of(st.floats(min_value=0.0, max_value=0.999999), st.sampled_from([0.0, 0.19, 0.2])),
    pick=st.integers(min_value=0, max_value=10),
    owner_view=st.booleans(),
)
def test_banner_render_changes_no_counts_and_creates_no_activity(
    app, monkeypatch, host_spec, others, draw, pick, owner_view
):
    _reset()
    client = app.test_client()  # fresh session per example
    host = _make(0, host_spec, enabled=True, published=True)
    for i, spec in enumerate(others, start=1):
        _make(i, spec)

    source = FixedRandom(draw, pick)
    # select_banner binds the stdlib module as a default arg, so patch its functions.
    monkeypatch.setattr(random, "random", lambda: source.random())
    monkeypatch.setattr(
        random, "choices", lambda population, weights=None, **kw: source.choices(population, weights)
    )
    g.pop("_login_user", None)  # Flask-Login caches the user on the shared app context

    before = {w.id: w.visitor_count for w in Website.query.all()}
    activity_before = Activity.query.count()

    if owner_view:
        _login(client, host.owner_id)

    captured = []

    def _record(sender, template, context, **extra):
        captured.append(context.get("bannerswap_ad"))

    template_rendered.connect(_record, app)
    try:
        resp = client.get(f"/{host.category}/{host.site_number}/")
    finally:
        template_rendered.disconnect(_record, app)
        g.pop("_login_user", None)  # do not leak the cached user into the next example

    assert resp.status_code == 200
    assert captured and captured[0] is not None  # a banner was selected

    db.session.expire_all()
    after = {w.id: w.visitor_count for w in Website.query.all()}
    expected = dict(before)
    if not owner_view:
        expected[host.id] += 1  # the ordinary single visit increment
    assert after == expected
    assert Activity.query.count() == activity_before == 0
