"""Board service examples."""
import pytest
from app.models import WebringPost
from app.services import board, webrings
from app.services.webrings import WebringError
from rings_helpers import make_site


def ring_with_two():
    a, b = make_site(1), make_site(2)
    ring = webrings.create_community(a, "Chat Ring", "A ring for chatting")
    webrings.respond(webrings.invite(ring, a, b, None).id, b, "accept")
    return ring, a, b


def test_post_is_cleaned_and_listed_newest_first(app):
    ring, a, b = ring_with_two()
    board.add_post(ring, a, "  first \t post\r\n\r\n\r\n\r\nsecond para  ")
    board.add_post(ring, b, "second post")
    posts = board.list_posts(ring.id)
    assert [p.body for p in posts] == ["second post", "first post\n\nsecond para"]


@pytest.mark.parametrize("raw", ["", "   ", "\x00\x01", "x" * 501, None])
def test_invalid_posts_are_rejected(app, raw):
    ring, a, _ = ring_with_two()
    with pytest.raises(WebringError) as caught:
        board.add_post(ring, a, raw)
    assert caught.value.status == 400
    assert WebringPost.query.count() == 0


def test_limit_boundaries(app):
    ring, a, _ = ring_with_two()
    board.add_post(ring, a, "x")
    board.add_post(ring, a, "y" * 500)
    assert WebringPost.query.count() == 2


def test_only_the_author_can_delete(app):
    ring, a, b = ring_with_two()
    post = board.add_post(ring, a, "mine")
    with pytest.raises(WebringError) as caught:
        board.delete_post(post.id, b, ring.id)
    assert caught.value.status == 404
    board.delete_post(post.id, a, ring.id)
    assert WebringPost.query.count() == 0


def test_creator_cannot_delete_another_members_post(app):
    ring, a, b = ring_with_two()
    post = board.add_post(ring, b, "not yours")
    with pytest.raises(WebringError):
        board.delete_post(post.id, a, ring.id)
    assert WebringPost.query.count() == 1


def test_delete_requires_matching_ring_and_membership(app):
    ring, a, b = ring_with_two()
    other = webrings.create_community(a, "Other Ring", "Another ring entirely")
    post = board.add_post(ring, a, "mine")
    with pytest.raises(WebringError):
        board.delete_post(post.id, a, other.id)
    membership = next(m for m in ring.memberships if m.website_id == a.id)
    webrings.respond(membership.id, a, "leave")
    with pytest.raises(WebringError):
        board.delete_post(post.id, a, ring.id)


def test_posts_remain_after_author_leaves(app):
    ring, a, b = ring_with_two()
    board.add_post(ring, b, "I was here")
    membership = next(m for m in ring.memberships if m.website_id == b.id)
    webrings.respond(membership.id, b, "leave")
    assert [p.body for p in board.list_posts(ring.id)] == ["I was here"]
    with pytest.raises(WebringError):
        board.add_post(ring, b, "again")
