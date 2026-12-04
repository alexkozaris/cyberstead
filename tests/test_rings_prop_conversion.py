"""Property 15: Conversion is idempotent and does not touch friendships.

**Validates: Requirements 3.1, 3.3, 3.4**
"""
from hypothesis import given, strategies as st

from app.extensions import db
from app.models import FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING, Friendship, Webring
from app.services import webrings
from app.services.friendships import canonical_pair
from rings_helpers import DB_BACKED, friendship_snapshot, make_site, reset_db

edge = st.tuples(
    st.integers(0, 6), st.integers(0, 6),
    st.sampled_from([FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING]),
)


@DB_BACKED
@given(st.lists(edge, max_size=14), st.sets(st.integers(0, 6), max_size=3))
def test_conversion_matches_components_and_is_idempotent(app, edges, unpublished):
    reset_db()
    sites = [make_site(n, published=n not in unpublished) for n in range(7)]
    seen = set()
    for a, b, status in edges:
        if a == b:
            continue
        low, high = canonical_pair(sites[a].id, sites[b].id)
        if (low, high) in seen:
            continue
        seen.add((low, high))
        db.session.add(Friendship(
            requester_id=sites[a].id, addressee_id=sites[b].id,
            low_id=low, high_id=high, status=status,
        ))
    db.session.commit()
    before = friendship_snapshot()
    graph = webrings.load_graph()
    expected = {tuple(webrings.ring_for(n, graph)) for n in graph}
    expected = {c for c in expected if len(c) >= 2}

    created = webrings.convert_friendship_rings()
    assert len(created) == len(expected)
    got = {tuple(webrings.active_member_ids(r.id)) for r in created}
    assert got == expected
    assert all(r.origin == "manual" and r.creator_id == min(webrings.active_member_ids(r.id))
               for r in created)
    assert friendship_snapshot() == before

    assert webrings.convert_friendship_rings() == []
    assert Webring.query.count() == len(expected)
    assert friendship_snapshot() == before
