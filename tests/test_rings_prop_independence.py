"""Property 4: Webrings do not interfere.

**Validates: Requirements 2.2, 2.3, 13.2.3, 13.2.6**
"""
from hypothesis import given, strategies as st

from app.extensions import db
from app.models import Friendship
from app.services import friendships, webrings
from rings_helpers import (
    DB_BACKED, PURE, friendship_snapshot, make_site, membership_snapshot, reset_db,
)

ids = st.integers(min_value=1, max_value=15)
statuses = st.sampled_from(["invited", "accepted", "declined", "left"])
rows_strategy = st.lists(st.tuples(ids, statuses), max_size=30)


@PURE
@given(rows_strategy, rows_strategy, rows_strategy, st.sets(ids, max_size=15))
def test_changing_one_ring_leaves_the_other_alone(rows_a, other_a, rows_b, published):
    before = webrings.active_ids(rows_b, published)
    webrings.active_ids(rows_a, published)
    webrings.active_ids(other_a, published)
    assert webrings.active_ids(rows_b, published) == before


@DB_BACKED
@given(st.integers(0, 3), st.sampled_from(["leave", "unpublish"]))
def test_leaving_one_ring_changes_nothing_else(app, who, how):
    reset_db()
    sites = [make_site(n) for n in range(5)]
    a = webrings.create_community(sites[0], "Ring Alpha", "The first test ring")
    b = webrings.create_community(sites[1], "Ring Beta", "The second test ring")
    for site in sites[1:4]:
        m = webrings.invite(a, sites[0], site, None)
        webrings.respond(m.id, site, "accept")
    for site in (sites[0], sites[2], sites[3]):
        m = webrings.invite(b, sites[1], site, None)
        webrings.respond(m.id, site, "accept")
    friendships.request_friendship(sites[0], sites[4])
    friendships_before = friendship_snapshot()
    ring_b_before = webrings.active_member_ids(b.id)
    others_before = membership_snapshot(exclude_ring=a.id)
    target = sites[1:4][who % 3]
    if how == "leave":
        row = [m for m in webrings.memberships_for(target) if m["webring"].id == a.id][0]
        webrings.respond(row["membership"].id, target, "leave")
        assert membership_snapshot(exclude_ring=a.id) == others_before
        assert webrings.active_member_ids(b.id) == ring_b_before
    else:
        # Unpublishing a Homestead only affects computed navigation, never rows.
        target.is_published = False
        db.session.commit()
        assert membership_snapshot() != []
        assert membership_snapshot(exclude_ring=a.id) == others_before
    assert friendship_snapshot() == friendships_before
    assert Friendship.query.count() == len(friendships_before)
