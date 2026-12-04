"""Property 12: Board order and isolation.

**Validates: Requirements 15.1, 15.8, 13.2.12**
"""
from datetime import datetime, timedelta, timezone
from hypothesis import given, strategies as st
from app.extensions import db
from app.models import WebringPost
from app.services import board, webrings
from rings_helpers import DB_BACKED, make_site, reset_db

posts = st.lists(st.tuples(st.integers(0, 2), st.integers(0, 30)), max_size=70)


@DB_BACKED
@given(posts)
def test_each_board_lists_only_its_posts_newest_first_at_most_fifty(app, plan):
    reset_db()
    site = make_site(1)
    rings = [webrings.create_community(site, f"Ring {n} Name", "A ring for ordering") for n in range(3)]
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    for ring_index, minutes in plan:
        db.session.add(WebringPost(
            webring_id=rings[ring_index].id, website_id=site.id, body="x",
            created_at=base + timedelta(minutes=minutes),
        ))
    db.session.commit()
    for index, ring in enumerate(rings):
        listed = board.list_posts(ring.id)
        assert all(p.webring_id == ring.id for p in listed)
        assert len(listed) == min(50, sum(1 for r, _ in plan if r == index))
        keys = [(p.created_at, p.id) for p in listed]
        assert keys == sorted(keys, reverse=True)
