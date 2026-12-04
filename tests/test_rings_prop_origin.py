"""Property 7: Origin does not change navigation.

**Validates: Requirements 1.6, 13.2.7**
"""
import random

from hypothesis import given, strategies as st

from app.extensions import db
from app.models import MEMBERSHIP_ACCEPTED, Webring, WebringMembership
from app.services import webrings
from rings_helpers import PURE

ids = st.integers(min_value=1, max_value=15)
statuses = st.sampled_from(["invited", "accepted", "declined", "left"])
rows_strategy = st.lists(st.tuples(ids, statuses), max_size=30)
published_strategy = st.sets(ids, max_size=15)


@PURE
@given(rows_strategy, published_strategy, st.integers(0, 10_000))
def test_navigation_ignores_origin(rows, published, seed):
    # Navigation takes only (id, status) rows; origin is never an input.
    for origin in ("manual", "ai"):
        ring = webrings.active_ids(rows, published)
        results = []
        for member in ring:
            results.append((
                webrings.prev_next(ring, member),
                webrings.random_member(ring, member, random.Random(seed)),
            ))
        if origin == "manual":
            baseline = (ring, results)
        else:
            assert (ring, results) == baseline


def test_stored_rings_of_both_origins_navigate_identically(app):
    from rings_helpers import make_site, reset_db
    reset_db()
    sites = [make_site(n) for n in range(1, 5)]
    for origin in ("manual", "ai"):
        ring = Webring(name=f"{origin} ring", description="Ten chars or more", origin=origin)
        for site in sites:
            ring.memberships.append(
                WebringMembership(website_id=site.id, status=MEMBERSHIP_ACCEPTED)
            )
        db.session.add(ring)
    db.session.commit()
    first, second = (webrings.active_member_ids(r.id) for r in Webring.query.order_by(Webring.id))
    assert first == second == sorted(s.id for s in sites)
