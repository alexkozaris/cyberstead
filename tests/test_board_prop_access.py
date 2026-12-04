"""Property 11: Board access equals accepted membership.

**Validates: Requirements 15.3, 15.12, 13.2.11**
"""
import pytest
from hypothesis import given, strategies as st
from app.models import WebringMembership
from app.services import board, webrings
from app.services.webrings import WebringError
from rings_helpers import DB_BACKED, make_site, reset_db

statuses = st.sampled_from([None, "invited", "accepted", "declined", "left"])


@DB_BACKED
@given(statuses)
def test_posting_allowed_only_for_accepted(app, status):
    reset_db()
    creator, other = make_site(1), make_site(2)
    ring = webrings.create_community(creator, "Board Ring", "A ring with a board")
    if status:
        db_status = "accepted" if status == "accepted" else status
        from app.extensions import db
        db.session.add(WebringMembership(webring_id=ring.id, website_id=other.id, status=db_status))
        db.session.commit()
    allowed = webrings.is_accepted_member(ring.id, other.id)
    assert allowed == (status == "accepted")
    if allowed:
        post = board.add_post(ring, other, "hello")
        board.delete_post(post.id, other, ring.id)
    else:
        with pytest.raises(WebringError) as caught:
            board.add_post(ring, other, "hello")
        assert caught.value.status == 404


@DB_BACKED
@given(st.integers(min_value=0, max_value=3))
def test_leaving_ends_access_but_keeps_posts(app, count):
    reset_db()
    creator, other = make_site(1), make_site(2)
    ring = webrings.create_community(creator, "Leave Ring", "A ring people leave")
    membership = webrings.invite(ring, creator, other, None)
    webrings.respond(membership.id, other, "accept")
    for i in range(count):
        board.add_post(ring, other, f"post {i}")
    webrings.respond(membership.id, other, "leave")
    with pytest.raises(WebringError):
        board.add_post(ring, other, "after leaving")
    assert len(board.list_posts(ring.id)) == count
