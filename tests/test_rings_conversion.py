"""Friendship-ring conversion examples."""
from app.extensions import db
from app.models import (
    FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING, Friendship, Webring, WebringMembership,
)
from app.services import webrings
from app.services.friendships import canonical_pair
from rings_helpers import make_site


def befriend(a, b, status=FRIENDSHIP_ACCEPTED):
    low, high = canonical_pair(a.id, b.id)
    db.session.add(Friendship(
        requester_id=a.id, addressee_id=b.id, low_id=low, high_id=high, status=status,
    ))
    db.session.commit()


def test_pending_requests_are_ignored(app):
    a, b = make_site(1), make_site(2)
    befriend(a, b, FRIENDSHIP_PENDING)
    assert webrings.convert_friendship_rings() == []
    assert Webring.query.count() == 0


def test_unpublished_members_are_excluded(app):
    a, b, c = make_site(1), make_site(2), make_site(3, published=False)
    befriend(a, b)
    befriend(b, c)
    (ring,) = webrings.convert_friendship_rings()
    assert sorted(m.website_id for m in ring.memberships) == sorted([a.id, b.id])
    assert ring.creator_id == min(a.id, b.id)
    assert ring.origin == "manual"
    assert all(m.status == "accepted" for m in ring.memberships)


def test_ring_that_lost_a_member_is_not_duplicated(app):
    a, b, c = make_site(1), make_site(2), make_site(3)
    befriend(a, b)
    befriend(b, c)
    (ring,) = webrings.convert_friendship_rings()
    row = WebringMembership.query.filter_by(webring_id=ring.id, website_id=c.id).one()
    webrings.respond(row.id, c, "leave")
    assert webrings.convert_friendship_rings() == []
    assert Webring.query.count() == 1


def test_name_collisions_get_a_suffix(app):
    a, b, c, d = (make_site(n) for n in range(1, 5))
    a.published_title = c.published_title = "Same Title"
    db.session.commit()
    befriend(a, b)
    befriend(c, d)
    rings = webrings.convert_friendship_rings()
    names = sorted(r.name for r in rings)
    assert names == ["Same Title and Neighbours", "Same Title and Neighbours #2"]
    assert all(len(n) <= 60 for n in names)
    assert all(r.description.startswith("A Webring that began as") for r in rings)


def test_friendships_are_not_modified(app):
    a, b = make_site(1), make_site(2)
    befriend(a, b)
    webrings.convert_friendship_rings()
    assert [(f.status, f.low_id, f.high_id) for f in Friendship.query.all()] == [
        (FRIENDSHIP_ACCEPTED, *canonical_pair(a.id, b.id))
    ]
