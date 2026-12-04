"""Properties 1, 2 and 10: circular traversal, Next/Previous inverses, Random.

**Validates: Requirements 10.3, 10.4, 13.2.1, 13.2.2, 13.2.10**
"""
import random

from hypothesis import given, strategies as st

from app.services.webrings import active_ids, prev_next, random_member
from rings_helpers import PURE

ids = st.integers(min_value=1, max_value=15)
statuses = st.sampled_from(["invited", "accepted", "declined", "left"])
rows_strategy = st.lists(st.tuples(ids, statuses), min_size=1, max_size=40)
published_strategy = st.sets(ids, max_size=15)


def _ring(rows, published):
    return active_ids(rows, published)


# Feature: ringmaster, Property 1: A traversal visits every active member exactly once
@PURE
@given(rows_strategy, published_strategy, st.data())
def test_traversal_visits_each_member_once(rows, published, data):
    ring = _ring(rows, published)
    if not ring:
        return
    start = data.draw(st.sampled_from(ring))
    seen, current = [], start
    for _ in range(len(ring)):
        seen.append(current)
        current = prev_next(ring, current)[1]
    assert sorted(seen) == ring
    assert current == start


# Feature: ringmaster, Property 2: Next and Previous are inverses
@PURE
@given(rows_strategy, published_strategy, st.data())
def test_next_and_previous_are_inverses(rows, published, data):
    ring = _ring(rows, published)
    if not ring:
        return
    member = data.draw(st.sampled_from(ring))
    previous, following = prev_next(ring, member)
    assert prev_next(ring, following)[0] == member
    assert prev_next(ring, previous)[1] == member


# Feature: ringmaster, Property 10: Random never returns the current site
@PURE
@given(rows_strategy, published_strategy, st.data(), st.randoms(use_true_random=False))
def test_random_never_returns_current(rows, published, data, rnd):
    ring = _ring(rows, published)
    if len(ring) < 2:
        assert random_member(ring, ring[0], rnd) is None if ring else True
        return
    member = data.draw(st.sampled_from(ring))
    picked = random_member(ring, member, rnd)
    assert picked in ring and picked != member
