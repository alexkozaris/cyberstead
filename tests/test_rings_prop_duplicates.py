"""Property 5: Duplicate memberships cannot exist.

**Validates: Requirements 1.3, 2.4, 13.2.5**
"""
from hypothesis import given, strategies as st

from app.models import Webring, WebringMembership
from app.services import webrings
from rings_helpers import DB_BACKED, make_site, reset_db

picks = st.lists(st.integers(min_value=0, max_value=4), min_size=1, max_size=12)


@DB_BACKED
@given(picks)
def test_repeated_invites_never_duplicate(app, targets):
    reset_db()
    sites = [make_site(n) for n in range(6)]
    creator = sites[5]
    ring = webrings.create_community(creator, "Dup Ring", "A ring for duplicate tests")
    first_rows = {}
    for index in targets:
        membership = webrings.invite(ring, creator, sites[index], "hello there")
        first_rows.setdefault(index, (membership.id, membership.explanation))
    for index in set(targets):
        rows = WebringMembership.query.filter_by(
            webring_id=ring.id, website_id=sites[index].id
        ).all()
        assert len(rows) == 1
        assert (rows[0].id, rows[0].explanation) == first_rows[index]


@DB_BACKED
@given(picks)
def test_ai_webring_with_repeated_members_has_one_row_each(app, targets):
    reset_db()
    sites = [make_site(n) for n in range(5)]
    members = [(sites[i], f"reason {k} here") for k, i in enumerate(targets)]
    ring = webrings.create_ai_webring("Repeat Ring", "A ring with repeats", members)
    rows = WebringMembership.query.filter_by(webring_id=ring.id).all()
    assert len(rows) == len(set(targets))
    first_reason = {}
    for k, i in enumerate(targets):
        first_reason.setdefault(i, f"reason {k} here")
    for row in rows:
        index = next(i for i, s in enumerate(sites) if s.id == row.website_id)
        assert row.explanation == first_reason[index]
        assert row.status == "invited"
    assert Webring.query.count() == 1
