"""Webring routes: directory, detail, navigation, The Ringmaster page and POST actions."""
import pytest

from app.extensions import db
from app.models import Webring, WebringMembership
from app.services import webrings
from rings_helpers import make_site
from rings_route_helpers import csrf_app, login_as, page_url


@pytest.fixture
def world(app):
    """Three published sites in one manual ring, a fourth outside it."""
    a, b, c, d = make_site(1), make_site(2), make_site(3), make_site(4)
    ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
    for site in (b, c):
        m = webrings.invite(ring, a, site, "welcome aboard")
        webrings.respond(m.id, site, "accept")
    return ring, a, b, c, d


def _membership(ring, site):
    return WebringMembership.query.filter_by(webring_id=ring.id, website_id=site.id).one()


# --- directory and detail ------------------------------------------------

def test_directory_lists_only_active_rings(world, client):
    ring, a, b, c, d = world
    webrings.create_community(d, "Lonely Ring", "A ring of only one member")
    text = client.get("/rings/").get_data(as_text=True)
    assert "Test Ring" in text and "Lonely Ring" not in text


def test_detail_active_ring_and_404s(world, client):
    ring, a, *_ = world
    assert client.get(f"/rings/{ring.id}/").status_code == 200
    assert client.get("/rings/9999/").status_code == 404
    lonely = webrings.create_community(world[4], "Lonely Ring", "A ring of only one member")
    assert client.get(f"/rings/{lonely.id}/").status_code == 404


def test_detail_hides_explanations_and_board_link_from_non_members(world, client, app):
    ring, a, b, c, d = world
    webrings.invite(ring, a, d, "secret explanation text")
    text = client.get(f"/rings/{ring.id}/").get_data(as_text=True)
    assert "secret explanation text" not in text and "/board" not in text
    member = login_as(app, "user2")
    assert f"/rings/{ring.id}/board" in member.get(f"/rings/{ring.id}/").get_data(as_text=True)
    outsider = login_as(app, "user4")
    assert "/board" not in outsider.get(f"/rings/{ring.id}/").get_data(as_text=True)


# --- navigation ------------------------------------------------------------

def test_navigation_redirects_with_ring_context(world, client):
    ring, a, b, c, d = world
    for action, expected in (("next", b), ("previous", c)):
        resp = client.get(f"/rings/{ring.id}/from/{a.site_number}/{action}")
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith(page_url(expected, ring.id))
    resp = client.get(f"/rings/{ring.id}/from/{a.site_number}/random")
    assert resp.status_code == 302 and f"ring={ring.id}" in resp.headers["Location"]
    assert not resp.headers["Location"].startswith(f"/{a.category}/{a.site_number}/")


def test_navigation_404_cases(world, client):
    ring, a, b, c, d = world
    assert client.get(f"/rings/{ring.id}/from/{d.site_number}/next").status_code == 404
    assert client.get(f"/rings/{ring.id}/from/99999/next").status_code == 404
    assert client.get(f"/rings/9999/from/{a.site_number}/next").status_code == 404
    webrings.respond(_membership(ring, b).id, b, "leave")
    assert client.get(f"/rings/{ring.id}/from/{b.site_number}/next").status_code == 404
    c.is_published = False
    db.session.commit()
    assert client.get(f"/rings/{ring.id}/from/{c.site_number}/next").status_code == 404
    assert client.get(f"/rings/{ring.id}/from/{a.site_number}/next").status_code == 404  # only one left


def test_legacy_neighbour_ring_urls_redirect_to_homestead(world, client):
    ring, a, *_ = world
    for action in ("previous", "next", "random"):
        resp = client.get(f"/neighbours/ring/{a.site_number}/{action}")
        assert resp.status_code == 302 and resp.headers["Location"] == page_url(a)
    assert client.get("/neighbours/ring/99999/next").status_code == 404


# --- The Ringmaster page and actions -----------------------------------------

def test_ringmaster_page_requires_login(client):
    resp = client.get("/ringmaster/")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_ringmaster_page_shows_invitations_and_memberships(world, app):
    ring, a, b, c, d = world
    webrings.invite(ring, a, d, "your pages fit this ring")
    client = login_as(app, "user4")
    text = client.get("/ringmaster/").get_data(as_text=True)
    assert "Test Ring" in text and "your pages fit this ring" in text
    assert "/ringmaster/membership/" in text


def test_create_community_route(world, app):
    client = login_as(app, "user4")
    resp = client.post("/ringmaster/new", data={"name": "Fresh Ring", "description": "A brand new ring"})
    assert resp.status_code == 302
    ring = Webring.query.filter_by(name="Fresh Ring").one()
    assert ring.creator_id == world[4].id and ring.origin == "manual"
    bad = client.post("/ringmaster/new", data={"name": "x", "description": "A brand new ring"})
    assert bad.status_code == 302 and Webring.query.filter_by(name="x").count() == 0


def test_invite_route_is_creator_only(world, app):
    ring, a, b, c, d = world
    outsider = login_as(app, "user4")
    resp = outsider.post(f"/rings/{ring.id}/invite", data={"site_number": a.site_number})
    assert resp.status_code == 404
    member = login_as(app, "user2")
    assert member.post(f"/rings/{ring.id}/invite", data={"site_number": d.site_number}).status_code == 404
    creator = login_as(app, "user1")
    assert creator.post(f"/rings/{ring.id}/invite", data={"site_number": d.site_number, "note": "come along"}).status_code == 302
    assert _membership(ring, d).status == "invited"


def test_accept_decline_leave_via_routes(world, app):
    ring, a, b, c, d = world
    m = webrings.invite(ring, a, d, "come along")
    client = login_as(app, "user4")
    assert client.post(f"/ringmaster/membership/{m.id}/accept").status_code == 302
    assert _membership(ring, d).status == "accepted"
    assert client.post(f"/ringmaster/membership/{m.id}/leave").status_code == 302
    assert _membership(ring, d).status == "left"
    assert client.post(f"/ringmaster/membership/{m.id}/decline").status_code == 302  # 409 flashed
    assert _membership(ring, d).status == "left"


def test_cannot_act_on_another_webmasters_membership(world, app):
    ring, a, b, c, d = world
    m = webrings.invite(ring, a, d, "come along")
    client = login_as(app, "user2")
    assert client.post(f"/ringmaster/membership/{m.id}/accept").status_code == 404
    assert _membership(ring, d).status == "invited"
    assert client.post("/ringmaster/membership/9999/accept").status_code == 404


def test_posts_need_login(world, client):
    ring, a, b, c, d = world
    m = _membership(ring, b)
    for url in ("/ringmaster/new", f"/rings/{ring.id}/invite", f"/ringmaster/membership/{m.id}/leave"):
        resp = client.post(url, data={})
        assert resp.status_code == 302 and "/login" in resp.headers["Location"]
    assert _membership(ring, b).status == "accepted"


def test_every_post_needs_a_csrf_token(tmp_path):
    flask_app = csrf_app(tmp_path)
    with flask_app.app_context():
        db.create_all()
        a, b = make_site(1), make_site(2)
        ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
        m = webrings.invite(ring, a, b, "come along")
        client = flask_app.test_client()
        urls = [
            "/ringmaster/new", f"/rings/{ring.id}/invite",
            f"/ringmaster/membership/{m.id}/accept",
            f"/rings/{ring.id}/board", f"/rings/{ring.id}/board/1/delete",
        ]
        for url in urls:
            assert client.post(url, data={}).status_code == 400
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
