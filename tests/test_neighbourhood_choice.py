"""Webmaster-chosen Neighbourhood: claim validation, immutability, URL stability."""
import re
from datetime import timedelta

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

from app.extensions import db
from app.models import User, Website, utcnow
from app.neighbourhoods import NEIGHBOURHOOD_KEYS
from app.services import classification, recommendations
from tests.conftest import StubBedrock
from tests.test_editor import (
    as_visitor, claimed, form, login_as, make_user, public_url,
)

CHOSEN = "QuarterMile"
OTHER = "MoshPit"
GOOD_TAGS = {"tags": ["classic cars"], "summary": "Added a page about cars."}


def claim_as(client, username, data):
    make_user(username)
    login_as(client, username)
    return client.post("/homestead/claim", data=data)


def claimed_in(client, username, key=CHOSEN):
    make_user(username)
    login_as(client, username)
    assert client.post("/homestead/claim", data={"neighbourhood": key}).status_code == 302
    return User.query.filter_by(username=username).one().website


@pytest.fixture
def ai(app):
    stub = StubBedrock(GOOD_TAGS)
    app.config["AI_ENABLED"] = True
    app.config["BEDROCK_MODEL_ID"] = "dummy-model"
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: stub
    return stub


# --- claim page ------------------------------------------------------------

def test_claim_dropdown_lists_nine_keys_none_preselected(client):
    make_user("alice")
    login_as(client, "alice")
    html = client.get("/homestead/claim").get_data(as_text=True)
    select = re.search(r'<select[^>]*name="neighbourhood".*?</select>', html, re.S).group(0)
    options = re.findall(r'<option value="([^"]*)"([^>]*)>', select)
    assert [v for v, _ in options if v] == list(NEIGHBOURHOOD_KEYS)
    assert len(NEIGHBOURHOOD_KEYS) == 9
    selected = [v for v, attrs in options if "selected" in attrs]
    assert selected == [""]


@pytest.mark.parametrize("data", [
    {},
    {"neighbourhood": ""},
    {"neighbourhood": "Gardening"},
    {"neighbourhood": "quartermile"},
    {"neighbourhood": "QUARTERMILE"},
    {"neighbourhood": " QuarterMile"},
])
def test_invalid_neighbourhood_rejected(client, data):
    resp = claim_as(client, "alice", data)
    assert resp.status_code == 400
    assert Website.query.count() == 0
    assert "form-error" in resp.get_data(as_text=True)


@pytest.mark.parametrize("key", NEIGHBOURHOOD_KEYS)
def test_each_valid_neighbourhood_stored(client, key):
    site = claimed_in(client, "alice", key)
    assert site.category == key
    assert Website.query.count() == 1


# --- immutability ----------------------------------------------------------

def test_category_and_url_stable_across_lifecycle(client, ai):
    site = claimed_in(client, "alice")
    url = public_url(site)
    assert url == f"/{CHOSEN}/{site.site_number}/"
    forged = {"category": OTHER, "neighbourhood": OTHER}

    def check():
        assert site.category == CHOSEN
        assert public_url(site) == url

    client.post("/homestead/save", data=form(body="draft", **forged))
    check()
    client.post("/homestead/publish", data=form(body="v1", **forged))
    check()
    assert as_visitor(client.application.test_client()).get(url).status_code == 200
    login_as(client, "alice")
    client.post("/homestead/unpublish", data=forged)
    check()
    client.post("/homestead/publish", data=form(body="v2", **forged))
    check()
    client.post("/homestead/reclassify", data=forged)
    check()


@pytest.mark.parametrize("response", [
    {**GOOD_TAGS, "category": OTHER},
    {**GOOD_TAGS, "category": "Gardening"},
    GOOD_TAGS,
])
def test_model_response_never_changes_category(client, ai, response):
    ai.response = response
    site = claimed_in(client, "alice")
    client.post("/homestead/publish", data=form(body="one"))
    assert site.category == CHOSEN
    assert site.tags == ["classic cars"]
    client.post("/homestead/reclassify")
    assert site.category == CHOSEN
    assert ai.call_count >= 2


def test_wrong_segment_redirects_to_chosen_neighbourhood(client):
    site = claimed_in(client, "alice")
    client.post("/homestead/publish", data=form())
    visitor = as_visitor(client.application.test_client())
    resp = visitor.get(f"/{OTHER}/{site.site_number}/")
    assert resp.status_code == 301
    assert resp.headers["Location"].endswith(f"/{CHOSEN}/{site.site_number}/")


def test_editor_shows_neighbourhood_read_only(client):
    claimed_in(client, "alice")
    html = client.get("/homestead/edit").get_data(as_text=True)
    assert CHOSEN in html
    names = re.findall(r'<(?:input|select|textarea)[^>]*\bname="([^"]*)"', html)
    assert "category" not in names and "neighbourhood" not in names


# --- prompt ----------------------------------------------------------------

def test_prompt_does_not_ask_for_a_neighbourhood(client, ai):
    system = classification.build_system_prompt()
    schema_lines = [l for l in system.splitlines() if l.startswith("{")]
    assert schema_lines and all("category" not in l.lower() for l in schema_lines)
    assert "neighbourhood" not in system.lower()
    for key in NEIGHBOURHOOD_KEYS:
        assert key not in system

    claimed_in(client, "alice")
    client.post("/homestead/publish", data=form())
    (call,) = ai.calls
    sent = call["system"][0]["text"] + call["messages"][0]["content"][0]["text"]
    assert sent.startswith(system)
    for key in NEIGHBOURHOOD_KEYS:
        assert key not in sent


# --- recommendations -------------------------------------------------------

def test_same_neighbourhood_bonus_uses_chosen_category(client, app):
    me = claimed_in(client, "alice")
    me.tags = []
    now = utcnow()
    others = {}
    for name, key, age in (("same", CHOSEN, 10), ("recent", OTHER, 0)):
        user = make_user(name)
        site = Website(
            owner_id=user.id, site_number=2000 + age, title=name, content_md="",
            customisation={}, category=key, tags=[], is_published=True,
            published_title=name, published_at=now - timedelta(days=age),
        )
        db.session.add(site)
        others[name] = site
    db.session.commit()

    recs = recommendations.recommend(me)
    assert [r.website.id for r in recs[:2]] == [others["same"].id, others["recent"].id]
    assert recs[0].same_category and recs[0].score == recommendations.CATEGORY_BONUS
    assert recs[1].score == 0


# --- property --------------------------------------------------------------

ACTIONS = st.sampled_from(["save", "publish", "unpublish", "reclassify"])
RESPONSES = st.sampled_from([
    {**GOOD_TAGS, "category": OTHER}, {**GOOD_TAGS, "category": "bogus"}, GOOD_TAGS,
])


@settings(max_examples=15, deadline=None,
          suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(steps=st.lists(st.tuples(ACTIONS, RESPONSES, st.sampled_from([OTHER, "x", ""])),
                      min_size=1, max_size=6))
def test_category_never_changes_property(app, steps):
    from flask import g

    stub = StubBedrock(GOOD_TAGS)
    app.config.update(AI_ENABLED=True, BEDROCK_MODEL_ID="dummy",
                      BEDROCK_CLIENT_FACTORY=lambda: stub)
    db.drop_all()
    db.create_all()
    g.pop("_login_user", None)
    client = app.test_client()
    site = claimed_in(client, "prop")
    for action, response, forged in steps:
        stub.response = response
        data = form(body=f"text {action} {forged}", category=forged, neighbourhood=forged)
        client.post(f"/homestead/{action}", data=data)
        db.session.refresh(site)
        assert site.category == CHOSEN
