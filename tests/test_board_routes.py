"""Board routes: member-only access, validation, escaping, author-only delete."""
import pytest

from app.models import WebringPost
from app.services import board, webrings
from rings_helpers import make_site
from rings_route_helpers import login_as


@pytest.fixture
def world(app):
    a, b, c, d, e = (make_site(n) for n in range(1, 6))
    ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
    m = webrings.invite(ring, a, b, "welcome aboard")
    webrings.respond(m.id, b, "accept")
    invited = webrings.invite(ring, a, c, "welcome aboard")
    declined = webrings.invite(ring, a, d, "welcome aboard")
    webrings.respond(declined.id, d, "decline")
    return ring, a, b, c, d, e, invited


def test_anonymous_gets_404(world, client):
    ring = world[0]
    assert client.get(f"/rings/{ring.id}/board").status_code == 404
    assert client.post(f"/rings/{ring.id}/board", data={"body": "hi"}).status_code == 404
    assert WebringPost.query.count() == 0


@pytest.mark.parametrize("username", ["user3", "user4", "user5"])  # invited, declined, non-member
def test_non_members_get_404(world, app, username):
    ring = world[0]
    client = login_as(app, username)
    assert client.get(f"/rings/{ring.id}/board").status_code == 404
    assert client.post(f"/rings/{ring.id}/board", data={"body": "hi"}).status_code == 404
    assert WebringPost.query.count() == 0


def test_unknown_board_is_404_for_members(world, app):
    assert login_as(app, "user1").get("/rings/9999/board").status_code == 404


def test_member_posts_and_sees_newest_first(world, app):
    ring = world[0]
    client = login_as(app, "user2")
    assert client.post(f"/rings/{ring.id}/board", data={"body": "first post"}).status_code == 302
    client.post(f"/rings/{ring.id}/board", data={"body": "second post"})
    text = client.get(f"/rings/{ring.id}/board").get_data(as_text=True)
    assert text.index("second post") < text.index("first post")


def test_validation_errors(world, app):
    ring = world[0]
    client = login_as(app, "user2")
    assert client.post(f"/rings/{ring.id}/board", data={"body": "   "}).status_code == 400
    assert client.post(f"/rings/{ring.id}/board", data={"body": "x" * 501}).status_code == 400
    assert WebringPost.query.count() == 0


def test_output_is_escaped(world, app):
    ring = world[0]
    client = login_as(app, "user2")
    client.post(f"/rings/{ring.id}/board", data={"body": "<script>alert(1)</script>"})
    text = client.get(f"/rings/{ring.id}/board").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in text and "&lt;script&gt;" in text


def test_only_the_author_deletes(world, app):
    ring, a, b = world[:3]
    post = board.add_post(ring, b, "mine")
    creator = login_as(app, "user1")
    assert creator.post(f"/rings/{ring.id}/board/{post.id}/delete").status_code == 404  # no moderation
    assert WebringPost.query.count() == 1
    author = login_as(app, "user2")
    assert author.post(f"/rings/{ring.id}/board/{post.id}/delete").status_code == 302
    assert WebringPost.query.count() == 0


def test_delete_with_wrong_ring_is_404(world, app):
    ring, a, b = world[:3]
    other = webrings.create_community(b, "Other Ring", "Another ring for tests")
    post = board.add_post(ring, b, "mine")
    client = login_as(app, "user2")
    assert client.post(f"/rings/{other.id}/board/{post.id}/delete").status_code == 404
    assert WebringPost.query.count() == 1


def test_access_ends_on_leaving_and_posts_remain(world, app):
    ring, a, b = world[:3]
    client = login_as(app, "user2")
    client.post(f"/rings/{ring.id}/board", data={"body": "still here"})
    membership = next(m for m in ring.memberships if m.website_id == b.id)
    assert client.post(f"/ringmaster/membership/{membership.id}/leave").status_code == 302
    assert client.get(f"/rings/{ring.id}/board").status_code == 404
    assert WebringPost.query.count() == 1
    creator = login_as(app, "user1")
    assert "still here" in creator.get(f"/rings/{ring.id}/board").get_data(as_text=True)
