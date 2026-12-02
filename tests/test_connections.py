"""Neighbours (friendships), webring membership/navigation and the webring panel."""
import random
from datetime import datetime, timezone

import pytest

from app.extensions import db
from app.models import (
    FRIENDSHIP_ACCEPTED, FRIENDSHIP_PENDING, Friendship, User, Website,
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


# ---- ring membership ----

def test_pending_excluded_from_rings(app):
    a, b = make_site("a", 1), make_site("b", 2)
    befriend(a, b, status=FRIENDSHIP_PENDING)
    assert webrings.ring_for_website(a.id) == [a.id]


def test_component_membership_is_transitive(app):
    sites = chain(4)
    other = make_site("lone", 3000)
    ids = sorted(s.id for s in sites)
    for s in sites:
        assert webrings.ring_for_website(s.id) == ids
    assert webrings.ring_for_website(other.id) == [other.id]


def test_separate_components_stay_separate(app):
    a, b = make_site("a", 1), make_site("b", 2)
    c, d = make_site("c", 3), make_site("d", 4)
    befriend(a, b)
    befriend(c, d)
    assert webrings.ring_for_website(a.id) == sorted([a.id, b.id])
    assert webrings.ring_for_website(c.id) == sorted([c.id, d.id])


def test_unpublished_members_excluded_and_break_ring(app):
    a, b, c = chain(3)
    b.is_published = False
    db.session.commit()
    assert webrings.ring_for_website(b.id) == []
    assert webrings.ring_for_website(a.id) == [a.id]
    assert webrings.ring_for_website(c.id) == [c.id]


def test_wraparound_prev_next(app):
    sites = chain(3)
    ring = webrings.ring_for_website(sites[0].id)
    first, last = ring[0], ring[-1]
    assert webrings.prev_next(ring, first)[0] == last
    assert webrings.prev_next(ring, last)[1] == first
    assert webrings.prev_next(ring, ring[1]) == (first, last)


def test_random_never_returns_current(app):
    sites = chain(4)
    ring = webrings.ring_for_website(sites[0].id)
    rng = random.Random(1)
    for current in ring:
        for _ in range(20):
            assert webrings.random_member(ring, current, rng) != current
    assert webrings.random_member([sites[0].id], sites[0].id) is None


# ---- ring routes ----

def canonical(site):
    return f"/{site.category}/{site.site_number}/"


def test_ring_routes_redirect_to_canonical_urls(client):
    sites = chain(3)
    ring = webrings.ring_for_website(sites[0].id)
    by_id = {s.id: s for s in sites}
    me = by_id[ring[0]]
    prev_site, next_site = by_id[ring[-1]], by_id[ring[1]]

    resp = client.get(f"/neighbours/ring/{me.site_number}/previous")
    assert resp.status_code == 302 and resp.headers["Location"].endswith(canonical(prev_site))
    resp = client.get(f"/neighbours/ring/{me.site_number}/next")
    assert resp.status_code == 302 and resp.headers["Location"].endswith(canonical(next_site))
    resp = client.get(f"/neighbours/ring/{me.site_number}/random")
    assert resp.status_code == 302
    loc = resp.headers["Location"]
    assert not loc.endswith(canonical(me))
    assert any(loc.endswith(canonical(s)) for s in sites if s is not me)


def test_ring_routes_404_for_lone_unpublished_or_unknown(client):
    lone = make_site("lone", 1)
    draft = make_site("draft", 2, published=False)
    for n in (lone.site_number, draft.site_number, 9876):
        for action in ("previous", "next", "random"):
            assert client.get(f"/neighbours/ring/{n}/{action}").status_code == 404


# ---- webring panel ----

def test_panel_renders_with_links_and_count(client):
    sites = chain(3)
    me = sites[0]
    resp = client.get(canonical(me))
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert 'class="webring-panel"' in body
    for action in ("previous", "next", "random"):
        assert f"/neighbours/ring/{me.site_number}/{action}" in body
    assert "3 Homesteads in this ring" in body


def test_panel_absent_for_ring_of_one(client):
    me = make_site("lone", 1)
    pending_peer = make_site("peer", 2)
    befriend(me, pending_peer, status=FRIENDSHIP_PENDING)
    body = client.get(canonical(me)).get_data(as_text=True)
    assert "webring-panel" not in body


def test_panel_absent_when_disabled_in_customisation(client):
    sites = chain(2)
    me = sites[0]
    me.published_customisation = {"webring_panel": False}
    db.session.commit()
    body = client.get(canonical(me)).get_data(as_text=True)
    assert "webring-panel" not in body
