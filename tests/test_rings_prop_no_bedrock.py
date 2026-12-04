"""Property 14: Unrelated pages make no Bedrock call.

Validates: Requirements 6.8, 13.4, 15.13
"""
from flask import g
from hypothesis import given, strategies as st

from app.services import webrings
from rings_helpers import DB_BACKED, make_site, reset_db
from rings_route_helpers import login_as, page_url


class ExplodingBedrock:
    def converse(self, **kwargs):
        raise AssertionError("Bedrock was called by an ordinary page")


@DB_BACKED
@given(
    action=st.sampled_from(["previous", "next", "random"]),
    context=st.one_of(st.none(), st.integers(-3, 10)),
)
def test_ordinary_pages_never_call_bedrock(app, action, context):
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda *a, **k: ExplodingBedrock()
    reset_db()
    a, b, c = make_site(1), make_site(2), make_site(3)
    ring = webrings.create_community(a, "Test Ring", "A ring made for tests")
    for site in (b, c):
        m = webrings.invite(ring, a, site, "welcome aboard")
        webrings.respond(m.id, site, "accept")
    anon = app.test_client()
    member = login_as(app, "user2")
    urls = [
        page_url(a, context), "/rings/", f"/rings/{ring.id}/",
        f"/rings/{ring.id}/from/{a.site_number}/{action}",
    ]
    for url in urls:
        g.pop("_login_user", None)
        assert anon.get(url).status_code in (200, 302)
    for url in ("/ringmaster/", f"/rings/{ring.id}/board"):
        g.pop("_login_user", None)
        assert member.get(url).status_code == 200
    g.pop("_login_user", None)
    assert member.post(f"/rings/{ring.id}/board", data={"body": "hello"}).status_code == 302
