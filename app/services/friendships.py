"""Friendship (Neighbours) rules: request, accept, decline, cancel, remove.

One row per website pair, keyed by the canonical (low_id, high_id). Functions
take the acting ``Website`` and raise ``FriendshipError`` when a rule is broken.
The error carries an HTTP status so route handlers can map it directly.
"""
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING, Friendship, Website, utcnow


class FriendshipError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def canonical_pair(a_id, b_id):
    return (a_id, b_id) if a_id < b_id else (b_id, a_id)


def find_between(a_id, b_id):
    """Return the friendship between two websites in either direction, or None."""
    low, high = canonical_pair(a_id, b_id)
    return Friendship.query.filter_by(low_id=low, high_id=high).first()


def request_friendship(requester, target):
    """Create a pending request from ``requester`` to ``target`` (both Websites)."""
    if requester is None or target is None:
        raise FriendshipError("Claim a Homestead first.", 400)
    if requester.id == target.id:
        raise FriendshipError("You cannot be your own Neighbour.", 400)
    if not requester.is_published:
        raise FriendshipError("Publish your Homestead before requesting Neighbours.", 400)
    if not target.is_published:
        raise FriendshipError("That Homestead is not published.", 404)
    if find_between(requester.id, target.id) is not None:
        raise FriendshipError("You are already Neighbours, or a request already exists.", 409)

    low, high = canonical_pair(requester.id, target.id)
    friendship = Friendship(
        requester_id=requester.id, addressee_id=target.id,
        low_id=low, high_id=high, status=FRIENDSHIP_PENDING,
    )
    db.session.add(friendship)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise FriendshipError("You are already Neighbours, or a request already exists.", 409)
    return friendship


def _get(friendship_id):
    friendship = db.session.get(Friendship, friendship_id)
    if friendship is None:
        raise FriendshipError("That request could not be found.", 404)
    return friendship


def accept(friendship_id, actor):
    """Only the addressee may accept a pending request."""
    friendship = _get(friendship_id)
    if actor is None or friendship.addressee_id != actor.id:
        raise FriendshipError("Only the receiving Webmaster can accept this request.", 403)
    if friendship.status != FRIENDSHIP_PENDING:
        raise FriendshipError("This request has already been answered.", 409)
    friendship.status = FRIENDSHIP_ACCEPTED
    friendship.responded_at = utcnow()
    db.session.commit()
    return friendship


def _delete_pending(friendship_id, allowed_id_attr, actor, denied_message):
    friendship = _get(friendship_id)
    if actor is None or getattr(friendship, allowed_id_attr) != actor.id:
        raise FriendshipError(denied_message, 403)
    if friendship.status != FRIENDSHIP_PENDING:
        raise FriendshipError("This request has already been answered.", 409)
    db.session.delete(friendship)
    db.session.commit()


def decline(friendship_id, actor):
    """Only the addressee may decline a pending request."""
    _delete_pending(friendship_id, "addressee_id", actor,
                    "Only the receiving Webmaster can decline this request.")


def cancel(friendship_id, actor):
    """Only the requester may cancel a pending request."""
    _delete_pending(friendship_id, "requester_id", actor,
                    "Only the Webmaster who sent this request can cancel it.")


def remove(friendship_id, actor):
    """Either party may remove an accepted friendship."""
    friendship = _get(friendship_id)
    if actor is None or actor.id not in (friendship.requester_id, friendship.addressee_id):
        raise FriendshipError("You are not part of this friendship.", 403)
    if friendship.status != FRIENDSHIP_ACCEPTED:
        raise FriendshipError("Only accepted Neighbours can be removed.", 409)
    db.session.delete(friendship)
    db.session.commit()


def connections_for(website):
    """Return (incoming, outgoing, neighbours) for a website.

    ``neighbours`` is a list of ``(friendship, other_website)`` ordered by the
    other site's id; incoming and outgoing are lists of friendships.
    """
    rows = (
        Friendship.query
        .filter(or_(Friendship.requester_id == website.id, Friendship.addressee_id == website.id))
        .order_by(Friendship.id)
        .all()
    )
    incoming = [f for f in rows
                if f.status == FRIENDSHIP_PENDING and f.addressee_id == website.id]
    outgoing = [f for f in rows
                if f.status == FRIENDSHIP_PENDING and f.requester_id == website.id]
    neighbours = [
        (f, f.addressee if f.requester_id == website.id else f.requester)
        for f in rows if f.status == FRIENDSHIP_ACCEPTED
    ]
    neighbours.sort(key=lambda pair: pair[1].id)
    return incoming, outgoing, neighbours


def find_website_by_site_number(site_number):
    return Website.query.filter_by(site_number=site_number).first()
