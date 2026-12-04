"""Property 3: Only accepted, published sites are active.

**Validates: Requirements 1.6, 10.2, 13.2.4**
"""
from hypothesis import given, strategies as st

from app.services.webrings import active_ids
from rings_helpers import PURE

ids = st.integers(min_value=1, max_value=15)
statuses = st.sampled_from(["invited", "accepted", "declined", "left"])
rows_strategy = st.lists(st.tuples(ids, statuses), max_size=40)
published_strategy = st.sets(ids, max_size=15)


@PURE
@given(rows_strategy, published_strategy)
def test_active_ids_are_exactly_accepted_and_published(rows, published):
    result = active_ids(rows, published)
    expected = {wid for wid, status in rows if status == "accepted" and wid in published}
    assert result == sorted(expected)
    assert len(result) == len(set(result))
    only_inactive = {wid for wid, status in rows if status != "accepted"} - expected
    assert not (only_inactive & set(result))
