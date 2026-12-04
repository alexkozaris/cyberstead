"""Webrings: stored webrings with explicit memberships.

The pure functions (plain ids and strings) carry the membership and navigation
rules. The database functions load rows and pass them through those rules.
The friendship graph functions remain only to support `convert_friendship_rings`.
No AI is involved here; The Ringmaster lives in `ringmaster.py`.
"""
import random as _random
import re
import unicodedata
from collections import deque

from flask import url_for
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (
    FRIENDSHIP_ACCEPTED, MEMBERSHIP_ACCEPTED, MEMBERSHIP_DECLINED, MEMBERSHIP_INVITED,
    MEMBERSHIP_LEFT, WEBRING_AI, WEBRING_MANUAL, Friendship, Webring, WebringMembership,
    Website, utcnow,
)

NAME_MIN, NAME_MAX = 3, 60
DESCRIPTION_MIN, DESCRIPTION_MAX = 10, 300
NOTE_MIN, NOTE_MAX = 5, 200
POST_MIN, POST_MAX = 1, 500
DUPLICATE_OVERLAP = 0.6
PREVIEW_LIMIT = 8

ACTION_ACCEPT, ACTION_DECLINE, ACTION_LEAVE = "accept", "decline", "leave"
TRANSITIONS = {
    (MEMBERSHIP_INVITED, ACTION_ACCEPT): MEMBERSHIP_ACCEPTED,
    (MEMBERSHIP_INVITED, ACTION_DECLINE): MEMBERSHIP_DECLINED,
    (MEMBERSHIP_ACCEPTED, ACTION_LEAVE): MEMBERSHIP_LEFT,
}


class WebringError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def active_ids(rows, published_ids):
    """Sorted, unique website ids that are accepted members and published.

    `rows` is an iterable of (website_id, status). This is the only definition
    of an Active_Member.
    """
    published = set(published_ids)
    return sorted({wid for wid, status in rows if status == MEMBERSHIP_ACCEPTED and wid in published})


def next_status(status, action):
    """New membership status for an action, or None when the transition is not allowed."""
    return TRANSITIONS.get((status, action))


_HORIZONTAL_SPACE = re.compile(r"[^\S\n]+")
_EXTRA_NEWLINES = re.compile(r"\n{3,}")


def clean_text(raw, min_len, max_len, multiline=False):
    """Return (text, error). Plain text only: control characters removed,
    whitespace collapsed, then the length is checked. Idempotent."""
    if not isinstance(raw, str):
        return None, "Text is required."
    text = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    if not multiline:
        text = text.replace("\n", " ")
    text = "".join(
        ch for ch in text
        if ch == "\n" or unicodedata.category(ch) != "Cc"
    )
    if multiline:
        lines = [_HORIZONTAL_SPACE.sub(" ", line).strip() for line in text.split("\n")]
        text = _EXTRA_NEWLINES.sub("\n\n", "\n".join(lines)).strip()
    else:
        text = " ".join(text.split())
    if len(text) < min_len:
        if min_len <= 1:
            return None, "Text cannot be empty."
        return None, f"Text must be at least {min_len} characters."
    if len(text) > max_len:
        return None, f"Text must be at most {max_len} characters."
    return text, None


def normalise_name(name):
    """Lower-case letters and digits with single spaces, for duplicate name checks."""
    letters = "".join(ch if ch.isalnum() else " " for ch in name.lower())
    return " ".join(letters.split())


def overlap_ratio(a, b):
    a, b = set(a), set(b)
    if not a or not b:
        return 0
    return len(a & b) / min(len(a), len(b))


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


# ---------------------------------------------------------------------------
# Database functions
# ---------------------------------------------------------------------------

def _published_ids():
    return [wid for (wid,) in Website.query.filter_by(is_published=True).with_entities(Website.id)]


def active_member_ids(ring_id):
    """Sorted ids of the Active_Members of one webring."""
    rows = (
        db.session.query(WebringMembership.website_id, WebringMembership.status)
        .join(Website, Website.id == WebringMembership.website_id)
        .filter(WebringMembership.webring_id == ring_id, Website.is_published.is_(True))
        .all()
    )
    return active_ids(rows, [wid for wid, _ in rows])


def count_active():
    """Number of Active_Webrings (two or more Active_Members)."""
    grouped = (
        db.session.query(WebringMembership.webring_id)
        .join(Website, Website.id == WebringMembership.website_id)
        .filter(WebringMembership.status == MEMBERSHIP_ACCEPTED, Website.is_published.is_(True))
        .group_by(WebringMembership.webring_id)
        .having(func.count(WebringMembership.id) >= 2)
    )
    return grouped.count()


def active_rings_for(website):
    """(Webring, member_ids) pairs where `website` is an Active_Member of an Active_Webring."""
    if website is None or not website.is_published:
        return []
    ring_ids = [
        rid for (rid,) in db.session.query(WebringMembership.webring_id).filter_by(
            website_id=website.id, status=MEMBERSHIP_ACCEPTED
        ).order_by(WebringMembership.webring_id)
    ]
    result = []
    for rid in ring_ids:
        members = active_member_ids(rid)
        if has_ring(members) and website.id in members:
            result.append((db.session.get(Webring, rid), members))
    return result


def widgets_for(website, ring_context=None):
    """Widget dicts for the public page, one per Active_Webring of `website`.

    The ring named by `ring_context` (when the site is in it) comes first and is
    highlighted. Any other context is ignored.
    """
    widgets = []
    for ring, members in active_rings_for(website):
        args = {"ring_id": ring.id, "site_number": website.site_number}
        widgets.append({
            "id": ring.id,
            "name": ring.name,
            "description": ring.description,
            "origin": ring.origin,
            "is_ai": ring.origin == WEBRING_AI,
            "count": member_count(members),
            "previous_url": url_for("rings.ring_previous", **args),
            "next_url": url_for("rings.ring_next", **args),
            "random_url": url_for("rings.ring_random", **args),
            "members_url": url_for("rings.detail", ring_id=ring.id),
            "highlighted": ring.id == ring_context,
        })
    widgets.sort(key=lambda w: not w["highlighted"])  # stable: keeps id order otherwise
    return widgets


def is_accepted_member(ring_id, website_id):
    if website_id is None:
        return False
    return db.session.query(WebringMembership.id).filter_by(
        webring_id=ring_id, website_id=website_id, status=MEMBERSHIP_ACCEPTED
    ).first() is not None


def _name_taken(name):
    wanted = normalise_name(name)
    return any(normalise_name(n) == wanted for (n,) in db.session.query(Webring.name))


def _find_membership(ring_id, website_id):
    return WebringMembership.query.filter_by(webring_id=ring_id, website_id=website_id).first()


def create_community(creator, name, description):
    """Create a manual Webring with the creator as its first accepted member."""
    if creator is None:
        raise WebringError("Claim a Homestead first.", 400)
    if not creator.is_published:
        raise WebringError("Publish your Homestead before starting a Webring.", 400)
    name, error = clean_text(name, NAME_MIN, NAME_MAX)
    if error:
        raise WebringError(f"Webring name: {error}")
    description, error = clean_text(description, DESCRIPTION_MIN, DESCRIPTION_MAX)
    if error:
        raise WebringError(f"Webring description: {error}")
    if _name_taken(name):
        raise WebringError("A Webring with that name already exists.", 409)
    now = utcnow()
    ring = Webring(name=name, description=description, origin=WEBRING_MANUAL, creator_id=creator.id)
    ring.memberships.append(WebringMembership(
        website_id=creator.id, status=MEMBERSHIP_ACCEPTED, invited_at=now, responded_at=now,
    ))
    db.session.add(ring)
    db.session.commit()
    return ring


def invite(webring, inviter, target, note=None):
    """Creator invites a published Homestead. An existing Membership is returned unchanged."""
    if inviter is None or webring is None or webring.creator_id != inviter.id:
        raise WebringError("Only the creator can invite Homesteads.", 403)
    if target is None or not target.is_published:
        raise WebringError("That Homestead is not published.", 404)
    if target.id == inviter.id:
        raise WebringError("You cannot invite your own Homestead.", 400)
    explanation = None
    if note is not None and str(note).strip():
        explanation, error = clean_text(note, NOTE_MIN, NOTE_MAX)
        if error:
            raise WebringError(f"Note: {error}")
    existing = _find_membership(webring.id, target.id)
    if existing is not None:
        return existing
    membership = WebringMembership(
        webring_id=webring.id, website_id=target.id, status=MEMBERSHIP_INVITED,
        explanation=explanation,
    )
    db.session.add(membership)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _find_membership(webring.id, target.id)
    return membership


def create_ai_webring(name, description, members):
    """Create an `ai` Webring and `invited` Memberships. `members` is [(Website, reason)].

    The caller (the Ringmaster) has already validated the text. A repeated
    Homestead in `members` keeps its first entry. Nothing is created without a
    commit, so a failure leaves no partial webring.
    """
    ring = Webring(name=name, description=description, origin=WEBRING_AI, creator_id=None)
    seen = set()
    for site, reason in members:
        if site.id in seen:
            continue
        seen.add(site.id)
        ring.memberships.append(WebringMembership(
            website_id=site.id, status=MEMBERSHIP_INVITED, explanation=reason,
        ))
    db.session.add(ring)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    return ring


def respond(membership_id, actor, action):
    """Accept, decline or leave. Only the Homestead's own Webmaster may do so."""
    membership = db.session.get(WebringMembership, membership_id) if membership_id else None
    if membership is None or actor is None or membership.website_id != actor.id:
        raise WebringError("No such Membership.", 404)
    new_status = next_status(membership.status, action)
    if new_status is None:
        raise WebringError("That is not possible for this Membership.", 409)
    if action == ACTION_ACCEPT and not actor.is_published:
        raise WebringError("Publish your Homestead before joining a Webring.", 400)
    membership.status = new_status
    membership.responded_at = utcnow()
    db.session.commit()
    return membership


def _preview_for(ring_id, website_id):
    rows = (
        WebringMembership.query.join(Website, Website.id == WebringMembership.website_id)
        .filter(
            WebringMembership.webring_id == ring_id,
            WebringMembership.website_id != website_id,
            WebringMembership.status.in_([MEMBERSHIP_INVITED, MEMBERSHIP_ACCEPTED]),
            Website.is_published.is_(True),
        )
        .order_by(WebringMembership.website_id)
        .limit(PREVIEW_LIMIT)
    )
    return [m.website for m in rows]


def invitations_for(website):
    """Pending invitations, each with a preview of up to eight other members."""
    if website is None:
        return []
    rows = WebringMembership.query.filter_by(
        website_id=website.id, status=MEMBERSHIP_INVITED
    ).order_by(WebringMembership.id)
    return [
        {"membership": m, "webring": m.webring, "preview": _preview_for(m.webring_id, website.id)}
        for m in rows
    ]


def memberships_for(website):
    """Accepted Memberships with the webring and its active member count."""
    if website is None:
        return []
    rows = WebringMembership.query.filter_by(
        website_id=website.id, status=MEMBERSHIP_ACCEPTED
    ).order_by(WebringMembership.webring_id)
    return [
        {"membership": m, "webring": m.webring,
         "active_count": len(active_member_ids(m.webring_id))}
        for m in rows
    ]


def convert_friendship_rings():
    """Create one manual Webring per friendship ring of two or more published sites.

    Idempotent: a component is skipped when one Webring already has a
    Membership row (any status) for every member. Friendship is only read.
    """
    graph = load_graph()
    components = {tuple(ring_for(node, graph)) for node in graph}
    created = []
    for members in sorted(components):
        if len(members) < 2:
            continue
        shared = None
        for wid in members:
            ring_ids = {rid for (rid,) in db.session.query(WebringMembership.webring_id)
                        .filter_by(website_id=wid)}
            shared = ring_ids if shared is None else shared & ring_ids
        if shared:
            continue
        creator = db.session.get(Website, members[0])
        base = f"{creator.published_title or creator.title} and Neighbours"
        name, counter = base[:NAME_MAX], 1
        while _name_taken(name):
            counter += 1
            suffix = f" #{counter}"
            name = base[:NAME_MAX - len(suffix)] + suffix
        now = utcnow()
        ring = Webring(
            name=name, description="A Webring that began as a group of connected Neighbours.",
            origin=WEBRING_MANUAL, creator_id=creator.id,
        )
        for wid in members:
            ring.memberships.append(WebringMembership(
                website_id=wid, status=MEMBERSHIP_ACCEPTED, invited_at=now, responded_at=now,
            ))
        db.session.add(ring)
        db.session.commit()
        created.append(ring)
    return created
