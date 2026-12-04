"""Property 9: Navigation stays valid after members leave or unpublish.

**Validates: Requirements 9.8, 10.1, 13.2.9**
"""
from hypothesis import given, strategies as st

from app.extensions import db
from app.services import webrings
from rings_helpers import DB_BACKED, PURE, make_site, reset_db

ids = st.integers(min_value=1, max_value=10)
ops = st.lists(st.tuples(st.sampled_from(["leave", "unpublish"]), ids), max_size=12)


@PURE
@given(st.sets(ids, min_size=1, max_size=10), ops)
def test_pure_sequence_stays_a_cycle(members, operations):
    status = {m: "accepted" for m in members}
    published = set(members)
    for op, wid in operations:
        if op == "leave" and status.get(wid) == "accepted":
            status[wid] = "left"
        elif op == "unpublish":
            published.discard(wid)
    ring = webrings.active_ids(status.items(), published)
    assert ring == sorted(m for m in members if status[m] == "accepted" and m in published)
    if webrings.has_ring(ring):
        seen, current = [], ring[0]
        for _ in ring:
            seen.append(current)
            current = webrings.prev_next(ring, current)[1]
        assert sorted(seen) == ring and current == ring[0]


@DB_BACKED
@given(ops)
def test_stored_ring_after_leave_and_unpublish(app, operations):
    reset_db()
    sites = [make_site(n) for n in range(1, 6)]
    ring = webrings.create_community(sites[0], "Cycle Ring", "A ring that loses members")
    for site in sites[1:]:
        m = webrings.invite(ring, sites[0], site, None)
        webrings.respond(m.id, site, "accept")
    by_id = {s.id: s for s in sites}
    for op, n in operations:
        site = sites[(n - 1) % len(sites)]
        if op == "leave":
            row = [m for m in webrings.memberships_for(site) if m["webring"].id == ring.id]
            if row:
                webrings.respond(row[0]["membership"].id, site, "leave")
        else:
            site.is_published = False
            db.session.commit()
    members = webrings.active_member_ids(ring.id)
    expected = sorted(
        s.id for s in sites
        if s.is_published and webrings.is_accepted_member(ring.id, s.id)
    )
    assert members == expected
    widgets = [r for r, _ in webrings.active_rings_for(by_id[members[0]])] if members else []
    if webrings.has_ring(members):
        assert len(widgets) == 1
        for m in members:
            assert webrings.prev_next(members, m) is not None
    else:
        assert widgets == []
