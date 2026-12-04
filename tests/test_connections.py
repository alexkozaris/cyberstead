"""Neighbours (friendships) and their separation from stored webrings."""
import random
from datetime import datetime, timezone

import pytest

from app.extensions import db
from app.models import (
    FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING, Friendship, User, Webring, Website,
)
from app.services import friendships, webrings
from app.services.friendships import FriendshipError

PASSWORD = "correct-horse-battery"


def make_site(username, site_number, published=True, category="QuarterMile"):
    user = User(username=username, password_hash="x")
    db.session.add(user)
    db.session.flush()
    site = Website(
        owner_id=user.id, site_number=site_number + (1000 if site_number < 1000 else 0), title=f"{username} title",
        content_md=f"{username} body", customisation={}, category=category,
    )
    if published:
        site.is_published = True
        site.published_title = f"{username} public title"
        site.published_content_md = f"{username} public body"
        site.published_customisation = {}
        site.published_at = datetime.now(timezone.utc)
    db.session.add(site)
    db.session.commit()
    return site


def login_as(client, username):
    from flask import g
    from werkzeug.security import generate_password_hash

    # Fixture app context is shared with test-client requests; clear the cached user.
    g.pop("_login_user", None)
    User.query.filter_by(username=username).one().password_hash = generate_password_hash(PASSWORD)
    db.session.commit()
    resp = client.post("/login", data={"username": username, "password": PASSWORD})
    assert resp.status_code == 302


def befriend(a, b, status=FRIENDSHIP_ACCEPTED):
    low, high = friendships.canonical_pair(a.id, b.id)
    f = Friendship(requester_id=a.id, addressee_id=b.id, low_id=low, high_id=high, status=status)
    db.session.add(f)
    db.session.commit()
    return f


def chain(n, start=2000):
    """n published sites joined in a line by accepted friendships."""
    sites = [make_site(f"u{start + i}", start + i) for i in range(n)]
    for a, b in zip(sites, sites[1:]):
        befriend(a, b)
    return sites


# ---- service rules ----

def test_request_creates_pending(app):
    a, b = make_site("a", 1), make_site("b", 2)
    f = friendships.request_friendship(a, b)
    assert f.status == FRIENDSHIP_PENDING
    assert (f.requester_id, f.addressee_id) == (a.id, b.id)


def test_no_self_friendship(app):
    a = make_site("a", 1)
    with pytest.raises(FriendshipError):
        friendships.request_friendship(a, a)
    assert Friendship.query.count() == 0


def test_no_duplicates_in_either_direction(app):
    a, b = make_site("a", 1), make_site("b", 2)
    friendships.request_friendship(a, b)
    for x, y in ((a, b), (b, a)):
        with pytest.raises(FriendshipError) as exc:
            friendships.request_friendship(x, y)
        assert exc.value.status == 409
    assert Friendship.query.count() == 1


def test_no_request_when_already_accepted(app):
    a, b = make_site("a", 1), make_site("b", 2)
    befriend(a, b)
    with pytest.raises(FriendshipError):
        friendships.request_friendship(b, a)


def test_unpublished_requester_or_target_rejected(app):
    pub = make_site("pub", 1)
    draft = make_site("draft", 2, published=False)
    with pytest.raises(FriendshipError):
        friendships.request_friendship(draft, pub)
    with pytest.raises(FriendshipError) as exc:
        friendships.request_friendship(pub, draft)
    assert exc.value.status == 404
    assert Friendship.query.count() == 0


def test_only_addressee_may_accept(app):
    a, b, c = make_site("a", 1), make_site("b", 2), make_site("c", 3)
    f = friendships.request_friendship(a, b)
    for actor in (a, c):
        with pytest.raises(FriendshipError) as exc:
            friendships.accept(f.id, actor)
        assert exc.value.status == 403
    assert db.session.get(Friendship, f.id).status == FRIENDSHIP_PENDING
    friendships.accept(f.id, b)
    assert db.session.get(Friendship, f.id).status == FRIENDSHIP_ACCEPTED


def test_cannot_accept_twice(app):
    a, b = make_site("a", 1), make_site("b", 2)
    f = friendships.request_friendship(a, b)
    friendships.accept(f.id, b)
    with pytest.raises(FriendshipError) as exc:
        friendships.accept(f.id, b)
    assert exc.value.status == 409


def test_only_addressee_may_decline(app):
    a, b = make_site("a", 1), make_site("b", 2)
    f = friendships.request_friendship(a, b)
    with pytest.raises(FriendshipError) as exc:
        friendships.decline(f.id, a)
    assert exc.value.status == 403
    friendships.decline(f.id, b)
    assert db.session.get(Friendship, f.id) is None


def test_only_requester_may_cancel(app):
    a, b = make_site("a", 1), make_site("b", 2)
    f = friendships.request_friendship(a, b)
    with pytest.raises(FriendshipError) as exc:
        friendships.cancel(f.id, b)
    assert exc.value.status == 403
    friendships.cancel(f.id, a)
    assert db.session.get(Friendship, f.id) is None


@pytest.mark.parametrize("remover", ["requester", "addressee"])
def test_either_party_may_remove_accepted(app, remover):
    a, b, c = make_site("a", 1), make_site("b", 2), make_site("c", 3)
    f = befriend(a, b)
    with pytest.raises(FriendshipError) as exc:
        friendships.remove(f.id, c)
    assert exc.value.status == 403
    friendships.remove(f.id, a if remover == "requester" else b)
    assert db.session.get(Friendship, f.id) is None


def test_cannot_remove_pending(app):
    a, b = make_site("a", 1), make_site("b", 2)
    f = friendships.request_friendship(a, b)
    with pytest.raises(FriendshipError) as exc:
        friendships.remove(f.id, a)
    assert exc.value.status == 409


# ---- routes ----

def test_request_and_accept_via_routes(client):
    a, b = make_site("alice", 1), make_site("bob", 2)
    login_as(client, "alice")
    assert client.post(f"/neighbours/request/{b.site_number}").status_code == 302
    f = Friendship.query.one()
    assert f.status == FRIENDSHIP_PENDING
    # Requester cannot accept.
    assert client.post(f"/neighbours/accept/{f.id}").status_code == 403
    client = client.application.test_client()
    login_as(client, "bob")
    assert client.post(f"/neighbours/accept/{f.id}").status_code == 302
    assert db.session.get(Friendship, f.id).status == FRIENDSHIP_ACCEPTED


def test_routes_require_login(client):
    make_site("alice", 1)
    resp = client.post("/neighbours/request/1001")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]
    assert client.get("/neighbours/").status_code == 302


def test_route_rejects_self_and_duplicate(client):
    a, b = make_site("alice", 1), make_site("bob", 2)
    login_as(client, "alice")
    client.post(f"/neighbours/request/{a.site_number}")
    client.post(f"/neighbours/request/{b.site_number}")
    client.post(f"/neighbours/request/{b.site_number}")
    assert Friendship.query.count() == 1


def test_route_request_to_unpublished_is_404(client):
    make_site("alice", 1)
    draft = make_site("bob", 2, published=False)
    login_as(client, "alice")
    assert client.post(f"/neighbours/request/{draft.site_number}").status_code == 404
    assert Friendship.query.count() == 0


def test_route_decline_cancel_remove_permissions(client):
    a, b, c = make_site("alice", 1), make_site("bob", 2), make_site("carol", 3)
    f = friendships.request_friendship(a, b)
    login_as(client, "alice")
    assert client.post(f"/neighbours/decline/{f.id}").status_code == 403
    assert client.post(f"/neighbours/cancel/{f.id}").status_code == 302
    assert db.session.get(Friendship, f.id) is None

    g2 = befriend(b, c)
    assert client.post(f"/neighbours/remove/{g2.id}").status_code == 403
    client = client.application.test_client()
    login_as(client, "carol")
    assert client.post(f"/neighbours/remove/{g2.id}").status_code == 302
    assert db.session.get(Friendship, g2.id) is None


# ---- friendships and stored webrings ----

def stored_ring(sites):
    """A manual Webring whose accepted members are `sites` (first is creator)."""
    ring = webrings.create_community(sites[0], "Test Ring", "A ring made for the tests.")
    for site in sites[1:]:
        membership = webrings.invite(ring, sites[0], site)
        webrings.respond(membership.id, site, "accept")
    return ring


def test_friendship_alone_creates_no_ring(app):
    sites = chain(3)
    assert Webring.query.count() == 0
    assert webrings.active_rings_for(sites[0]) == []


def test_friendship_changes_never_touch_memberships(app):
    a, b = make_site("a", 1), make_site("b", 2)
    ring = stored_ring([a, b])
    before = sorted((m.website_id, m.status) for m in ring.memberships)
    friendship = friendships.request_friendship(a, b)
    friendships.accept(friendship.id, b)
    friendships.remove(friendship.id, a)
    db.session.refresh(ring)
    assert sorted((m.website_id, m.status) for m in ring.memberships) == before


def test_conversion_turns_friendship_components_into_rings(app):
    sites = chain(3)
    created = webrings.convert_friendship_rings()
    assert len(created) == 1
    assert webrings.active_member_ids(created[0].id) == sorted(s.id for s in sites)


def test_pending_requests_do_not_convert(app):
    a, b = make_site("a", 1), make_site("b", 2)
    befriend(a, b, status=FRIENDSHIP_PENDING)
    assert webrings.convert_friendship_rings() == []


# ---- legacy ring routes ----

def canonical(site):
    return f"/{site.category}/{site.site_number}/"


def test_legacy_ring_routes_redirect_to_homestead_page(client):
    site = make_site("a", 1)
    for action in ("previous", "next", "random"):
        resp = client.get(f"/neighbours/ring/{site.site_number}/{action}")
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith(canonical(site))


# ---- webring widget ----

def test_widget_renders_with_links_and_count(client):
    sites = [make_site(f"u{n}", 2000 + n) for n in range(3)]
    ring = stored_ring(sites)
    body = client.get(canonical(sites[0])).get_data(as_text=True)
    assert 'class="webring-widget' in body
    for action in ("previous", "next", "random"):
        assert f"/rings/{ring.id}/from/{sites[0].site_number}/{action}" in body
    assert "3 Homesteads in this ring" in body


def test_widget_absent_without_a_ring(client):
    me = make_site("lone", 1)
    peer = make_site("peer", 2)
    befriend(me, peer)
    body = client.get(canonical(me)).get_data(as_text=True)
    assert "webring-widget" not in body


def test_widget_ignores_old_customisation_switch(client):
    sites = [make_site("a", 1), make_site("b", 2)]
    stored_ring(sites)
    sites[0].published_customisation = {"webring_panel": False}
    db.session.commit()
    body = client.get(canonical(sites[0])).get_data(as_text=True)
    assert "webring-widget" in body
