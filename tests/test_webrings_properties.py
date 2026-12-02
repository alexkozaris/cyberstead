"""Hypothesis property tests for the pure webring functions (Requirement 20.3)."""
import random

from hypothesis import given, settings, strategies as st

from app.models import FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING
from app.services.webrings import (
    build_graph,
    has_ring,
    member_count,
    prev_next,
    random_member,
    ring_for,
)

SETTINGS = settings(max_examples=100, deadline=None)

ids = st.integers(min_value=1, max_value=12)
statuses = st.sampled_from([FRIENDSHIP_PENDING, FRIENDSHIP_ACCEPTED])
edge_lists = st.lists(st.tuples(ids, ids, statuses), max_size=30)
published_sets = st.sets(ids, max_size=12)


def components(graph):
    return {tuple(ring_for(n, graph)) for n in graph}


@SETTINGS
@given(edge_lists, published_sets)
def test_pending_edges_never_create_membership(edges, published):
    pending = [(a, b, FRIENDSHIP_PENDING) for a, b, _ in edges]
    graph = build_graph(pending, published)
    for n in published:
        assert ring_for(n, graph) == [n]
    # Dropping pending edges from a mixed list changes nothing.
    accepted_only = [e for e in edges if e[2] == FRIENDSHIP_ACCEPTED]
    assert build_graph(edges, published) == build_graph(accepted_only, published)


@SETTINGS
@given(edge_lists, published_sets)
def test_ring_is_symmetric(edges, published):
    graph = build_graph(edges, published)
    for n in graph:
        ring = ring_for(n, graph)
        assert n in ring
        for m in ring:
            assert ring_for(m, graph) == ring


@SETTINGS
@given(edge_lists, published_sets, st.randoms(use_true_random=False))
def test_ring_independent_of_edge_order(edges, published, rnd):
    shuffled = list(edges)
    rnd.shuffle(shuffled)
    g1 = build_graph(edges, published)
    g2 = build_graph(shuffled, published)
    assert g1 == g2
    for n in g1:
        assert ring_for(n, g1) == ring_for(n, g2)


@SETTINGS
@given(edge_lists, published_sets)
def test_prev_next_form_single_cycle_and_are_inverse(edges, published):
    graph = build_graph(edges, published)
    for n in graph:
        ring = ring_for(n, graph)
        for m in ring:
            prev_id, next_id = prev_next(ring, m)
            assert prev_next(ring, prev_id)[1] == m
            assert prev_next(ring, next_id)[0] == m
        # Walking next from any start visits every member exactly once.
        visited = []
        cur = n
        for _ in ring:
            visited.append(cur)
            cur = prev_next(ring, cur)[1]
        assert cur == n
        assert sorted(visited) == ring
        assert len(set(visited)) == member_count(ring)
        assert has_ring(ring) == (len(ring) >= 2)


@SETTINGS
@given(edge_lists, published_sets, st.integers(0, 10_000))
def test_random_member(edges, published, seed):
    graph = build_graph(edges, published)
    for n in graph:
        ring = ring_for(n, graph)
        pick = random_member(ring, n, random.Random(seed))
        if len(ring) > 1:
            assert pick in ring and pick != n
        else:
            assert pick is None


@SETTINGS
@given(edge_lists, published_sets, ids)
def test_unpublished_sites_never_appear(edges, published, probe):
    graph = build_graph(edges, published)
    assert set(graph) == set(published)
    for neighbours in graph.values():
        assert neighbours <= published
    for n in graph:
        assert set(ring_for(n, graph)) <= published
    if probe not in published:
        assert ring_for(probe, graph) == []
        assert prev_next([], probe) is None


@SETTINGS
@given(edge_lists, published_sets)
def test_components_partition_nodes(edges, published):
    graph = build_graph(edges, published)
    rings = components(graph)
    members = [m for ring in rings for m in ring]
    assert len(members) == len(set(members))  # disjoint
    assert set(members) == set(graph)  # cover every node
