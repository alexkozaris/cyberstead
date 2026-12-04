"""Property 6: Status transitions follow the table.

**Validates: Requirements 2.6**
"""
from hypothesis import given, strategies as st

from app.services.webrings import TRANSITIONS, next_status
from rings_helpers import PURE

STATUSES = ["invited", "accepted", "declined", "left"]
ACTIONS = ["accept", "decline", "leave", "bogus"]


@PURE
@given(st.sampled_from(STATUSES + ["nonsense"]), st.sampled_from(ACTIONS))
def test_next_status_only_for_allowed_pairs(status, action):
    result = next_status(status, action)
    if (status, action) in TRANSITIONS:
        assert result == TRANSITIONS[(status, action)]
    else:
        assert result is None
    assert len(TRANSITIONS) == 3


@PURE
@given(st.lists(st.sampled_from(ACTIONS), max_size=12))
def test_action_sequences_stay_valid(actions):
    status = "invited"
    visited = [status]
    for action in actions:
        new = next_status(status, action)
        if new is not None:
            status = new
        assert status in STATUSES
        visited.append(status)
    for earlier, later in zip(visited, visited[1:]):
        if earlier in ("declined", "left"):
            assert later == earlier
