"""Membership rules: accept, decline, leave, create, invite."""
import pytest

from app.models import Friendship, Webring, WebringMembership
from app.services import webrings
from app.services.webrings import WebringError
from rings_helpers import make_site


@pytest.fixture
def ring(app):
    creator, other, third = make_site(1), make_site(2), make_site(3)
    ring = webrings.create_community(creator, "Test Ring", "A ring made for tests")
    return ring, creator, other, third


def _invite(ring, creator, target):
    return webrings.invite(ring, creator, target, "come on in")


def test_create_community_makes_creator_accepted(ring):
    ring, creator, *_ = ring
    row = WebringMembership.query.filter_by(webring_id=ring.id, website_id=creator.id).one()
    assert row.status == "accepted" and ring.origin == "manual" and ring.creator_id == creator.id


def test_create_community_needs_published_creator(app):
    draft = make_site(1, published=False)
    with pytest.raises(WebringError):
        webrings.create_community(draft, "Test Ring", "A ring made for tests")
    assert Webring.query.count() == 0


def test_create_community_validates_text_and_duplicate_names(ring):
    ring, creator, *_ = ring
    with pytest.raises(WebringError):
        webrings.create_community(creator, "ab", "A ring made for tests")
    with pytest.raises(WebringError):
        webrings.create_community(creator, "Fine Name", "short")
    with pytest.raises(WebringError) as excinfo:
        webrings.create_community(creator, "test  RING!", "A ring made for tests")
    assert excinfo.value.status == 409


def test_accept_sets_status_and_time(ring):
    ring, creator, other, _ = ring
    m = _invite(ring, creator, other)
    assert m.status == "invited"
    webrings.respond(m.id, other, "accept")
    assert m.status == "accepted" and m.responded_at is not None


def test_decline_and_leave(ring):
    ring, creator, other, third = ring
    declined = _invite(ring, creator, other)
    webrings.respond(declined.id, other, "decline")
    assert declined.status == "declined"
    joined = _invite(ring, creator, third)
    webrings.respond(joined.id, third, "accept")
    webrings.respond(joined.id, third, "leave")
    assert joined.status == "left"


def test_invalid_transitions_are_refused(ring):
    ring, creator, other, _ = ring
    m = _invite(ring, creator, other)
    with pytest.raises(WebringError):
        webrings.respond(m.id, other, "leave")
    webrings.respond(m.id, other, "decline")
    with pytest.raises(WebringError):
        webrings.respond(m.id, other, "accept")
    assert m.status == "declined"


def test_wrong_owner_gets_404_and_nothing_changes(ring):
    ring, creator, other, third = ring
    m = _invite(ring, creator, other)
    with pytest.raises(WebringError) as excinfo:
        webrings.respond(m.id, third, "accept")
    assert excinfo.value.status == 404
    assert m.status == "invited"
    with pytest.raises(WebringError):
        webrings.respond(99999, third, "accept")


def test_accept_while_unpublished_is_refused(ring):
    from app.extensions import db
    ring, creator, other, _ = ring
    m = _invite(ring, creator, other)
    other.is_published = False
    db.session.commit()
    with pytest.raises(WebringError):
        webrings.respond(m.id, other, "accept")
    assert m.status == "invited"


def test_only_creator_can_invite(ring):
    ring, creator, other, third = ring
    with pytest.raises(WebringError) as excinfo:
        webrings.invite(ring, other, third, None)
    assert excinfo.value.status == 403
    assert WebringMembership.query.filter_by(website_id=third.id).count() == 0


def test_invite_self_and_unpublished_refused(ring):
    ring, creator, *_ = ring
    draft = make_site(9, published=False)
    with pytest.raises(WebringError):
        webrings.invite(ring, creator, creator, None)
    with pytest.raises(WebringError):
        webrings.invite(ring, creator, draft, None)


@pytest.mark.parametrize("final", [None, "accept", "decline", "leave"])
def test_invite_with_existing_membership_returns_it_unchanged(ring, final):
    ring, creator, other, _ = ring
    first = _invite(ring, creator, other)
    if final == "accept":
        webrings.respond(first.id, other, "accept")
    elif final == "decline":
        webrings.respond(first.id, other, "decline")
    elif final == "leave":
        webrings.respond(first.id, other, "accept")
        webrings.respond(first.id, other, "leave")
    status = first.status
    again = webrings.invite(ring, creator, other, "a different note")
    assert again.id == first.id and again.status == status
    assert WebringMembership.query.filter_by(website_id=other.id).count() == 1


def test_no_friendship_is_created(ring):
    ring, creator, other, _ = ring
    m = _invite(ring, creator, other)
    webrings.respond(m.id, other, "accept")
    webrings.respond(m.id, other, "leave")
    assert Friendship.query.count() == 0
