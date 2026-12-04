"""Public Homestead pages: widget data, ring context, who counts as a member."""
import pytest

from app.models import Webring
from app.services import webrings
from rings_helpers import make_site
from rings_route_helpers import captured_contexts, login_as, page_url


def _rings_context(client, url):
    with captured_contexts() as seen:
        resp = client.get(url)
    assert resp.status_code == 200
    return next(ctx["rings"] for name, ctx in seen if name == "homestead/page.html")


def _join(ring, creator, site):
    m = webrings.invite(ring, creator, site, "welcome aboard")
    webrings.respond(m.id, site, "accept")
    return m


@pytest.fixture
def two_rings(app):
    a, b, c, d = make_site(1), make_site(2), make_site(3), make_site(4)
    first = webrings.create_community(a, "First Ring", "The first ring of the day")
    second = webrings.create_community(b, "Second Ring", "The second ring of the day")
    _join(first, a, b)
    _join(first, a, c)
    _join(second, b, a)
    return first, second, a, b, c, d


def test_widgets_for_two_rings_in_id_order(two_rings, client):
    first, second, a, b, c, d = two_rings
    rings = _rings_context(client, page_url(a))
    assert [w["id"] for w in rings] == [first.id, second.id]
    assert [w["count"] for w in rings] == [3, 2]
    assert not any(w["highlighted"] for w in rings)
    assert rings[0]["name"] == "First Ring" and rings[0]["is_ai"] is False
    assert rings[0]["next_url"] == f"/rings/{first.id}/from/{a.site_number}/next"
    assert rings[0]["members_url"] == f"/rings/{first.id}/"


def test_ring_context_goes_first_and_is_highlighted(two_rings, client):
    first, second, a, *_ = two_rings
    rings = _rings_context(client, page_url(a, second.id))
    assert [w["id"] for w in rings] == [second.id, first.id]
    assert [w["highlighted"] for w in rings] == [True, False]


@pytest.mark.parametrize("query", ["?ring=abc", "?ring=9999", "?ring=-1", "?ring="])
def test_invalid_ring_context_is_ignored(two_rings, client, query):
    first, second, a, *_ = two_rings
    rings = _rings_context(client, page_url(a) + query)
    assert [w["id"] for w in rings] == [first.id, second.id]
    assert not any(w["highlighted"] for w in rings)


def test_ring_context_for_a_ring_the_site_is_not_in_is_ignored(two_rings, client):
    first, second, a, b, c, d = two_rings
    rings = _rings_context(client, page_url(c, second.id))
    assert [w["id"] for w in rings] == [first.id]
    assert not rings[0]["highlighted"]


def test_ai_ring_is_flagged(app, client):
    a, b, c = make_site(1), make_site(2), make_site(3)
    ring = webrings.create_ai_webring("Found By AI", "Found by the Ringmaster", [(a, "why one"), (b, "why two")])
    for m in ring.memberships:
        webrings.respond(m.id, m.website, "accept")
    rings = _rings_context(client, page_url(a))
    assert rings[0]["is_ai"] is True and rings[0]["origin"] == "ai"


def test_no_widget_below_two_active_members(app, client):
    a, b = make_site(1), make_site(2)
    ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
    webrings.invite(ring, a, b, "welcome aboard")
    assert _rings_context(client, page_url(a)) == []


def test_widget_ignores_the_webring_panel_toggle(two_rings, client):
    first, second, a, *_ = two_rings
    a.published_customisation = {"webring_panel": False}
    from app.extensions import db
    db.session.commit()
    assert len(_rings_context(client, page_url(a))) == 2


def test_pending_declined_left_and_unpublished_members_are_absent(app, client):
    a, b, c, d, e = (make_site(n) for n in range(1, 6))
    ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
    _join(ring, a, b)
    webrings.invite(ring, a, c, "welcome aboard")          # pending
    decl = webrings.invite(ring, a, d, "welcome aboard")
    webrings.respond(decl.id, d, "decline")
    left = _join(ring, a, e)
    webrings.respond(left.id, e, "leave")
    assert _rings_context(client, page_url(a))[0]["count"] == 2
    for outsider in (c, d, e):
        assert _rings_context(client, page_url(outsider)) == []
    b.is_published = False
    from app.extensions import db
    db.session.commit()
    assert _rings_context(client, page_url(a)) == []


def test_pages_hold_no_board_data(two_rings, client):
    first, second, a, b, *_ = two_rings
    from app.services import board
    board.add_post(first, a, "a secret board message")
    assert "secret board message" not in client.get(page_url(a)).get_data(as_text=True)
