"""Webrings: connected components of accepted friendships between published websites.

The graph functions are pure (plain ids and edge tuples). Only `load_graph`
touches the database. Rings are computed on demand and never persisted.
No AI is involved.
"""
import random as _random
from collections import deque

from ..models import FRIENDSHIP_ACCEPTED, Friendship, Website


def build_graph(edges, published_ids):
    """Build an adjacency dict {website_id: set(neighbour_ids)}.

    `edges` is an iterable of (a_id, b_id, status). Only accepted edges whose
    two ends are both published (and distinct) are used. Every published id
    appears as a key, so isolated sites are present with an empty set.
    """
    published = set(published_ids)
    graph = {wid: set() for wid in published}
    for a, b, status in edges:
        if status != FRIENDSHIP_ACCEPTED or a == b:
            continue
        if a in published and b in published:
            graph[a].add(b)
            graph[b].add(a)
    return graph


def ring_for(website_id, graph):
    """Return the sorted member ids of the component containing website_id.

    Returns [] if the website is not in the graph (e.g. unpublished). A site
    with no accepted friends returns a one-member list.
    """
    if website_id not in graph:
        return []
    seen = {website_id}
    queue = deque([website_id])
    while queue:
        node = queue.popleft()
        for neighbour in graph[node]:
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return sorted(seen)


def prev_next(ring, current):
    """Return (prev_id, next_id) with wraparound, or None if current is not in the ring."""
    if current not in ring:
        return None
    index = ring.index(current)
    return ring[(index - 1) % len(ring)], ring[(index + 1) % len(ring)]


def random_member(ring, current, rng=None):
    """Pick a ring member other than current. Returns None if there is no other member."""
    others = [member for member in ring if member != current]
    if not others:
        return None
    return (rng or _random).choice(others)


def member_count(ring):
    return len(ring)


def has_ring(ring):
    """Rings of fewer than two members show no panel."""
    return len(ring) >= 2


def load_graph():
    """Load the graph from the database (published websites, all friendship rows)."""
    published_ids = [wid for (wid,) in Website.query.filter_by(is_published=True).with_entities(Website.id)]
    edges = [
        (low, high, status)
        for low, high, status in Friendship.query.with_entities(
            Friendship.low_id, Friendship.high_id, Friendship.status
        )
    ]
    return build_graph(edges, published_ids)


def ring_for_website(website_id):
    """Convenience: load the graph and return the ring (sorted website ids) for a website."""
    return ring_for(website_id, load_graph())
