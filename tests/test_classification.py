"""Classification: response validation, failure handling, retry, no-call rules.

Bedrock is always a StubBedrock injected via BEDROCK_CLIENT_FACTORY.
"""
import pytest
from botocore.exceptions import ClientError, ConnectTimeoutError, ReadTimeoutError

from app.extensions import db
from app.models import Activity, Friendship, User
from app.services import classification, publishing
from tests.conftest import StubBedrock
from tests.test_editor import as_visitor, claimed, form, login_as, public_url

GOOD = {
    "tags": ["classic cars", "turbocharging"],
    "summary": "Added a section about rebuilding a turbocharger.",
}


@pytest.fixture
def bedrock(app):
    stub = StubBedrock(GOOD)
    app.config["AI_ENABLED"] = True
    app.config["BEDROCK_MODEL_ID"] = "dummy-model"
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: stub
    return stub


def publish(client, **kw):
    resp = client.post("/homestead/publish", data=form(**kw))
    assert resp.status_code == 302
    from flask import g

    g.pop("_login_user", None)


def activities(site):
    return Activity.query.filter_by(website_id=site.id).order_by(Activity.id).all()


def throttle():
    return ClientError({"Error": {"Code": "ThrottlingException", "Message": "slow"}}, "Converse")


# --- classify() ------------------------------------------------------------

def test_valid_response(app, bedrock):
    result = classification.classify(("Cars", "I love cars"))
    assert result.ok
    assert result.tags == ["classic cars", "turbocharging"]
    assert result.summary == GOOD["summary"]
    assert bedrock.call_count == 1


def test_returned_category_is_ignored(app, bedrock):
    bedrock.response = {**GOOD, "category": "Gardening"}
    result = classification.classify(("t", "c"))
    assert result.ok and result.tags == GOOD["tags"]


def test_malformed_json_rejected(app, bedrock):
    bedrock.response = '{"tags": ['
    result = classification.classify(("t", "c"))
    assert not result.ok and result.error == classification.ERR_PARSE


def test_code_fenced_json_accepted(app, bedrock):
    import json

    bedrock.response = "Here you go:\n```json\n" + json.dumps(GOOD) + "\n```"
    result = classification.classify(("t", "c"))
    assert result.ok and result.tags == GOOD["tags"]


def test_tags_normalised_deduplicated_and_capped(app, bedrock):
    tags = ["  Classic   CARS!! ", "classic cars", "x", "a" * 41, 7, "Turbo-Charging"]
    tags += [f"tag number {i}" for i in range(20)]
    bedrock.response = {**GOOD, "tags": tags}
    result = classification.classify(("t", "c"))
    assert result.ok
    assert result.tags[:2] == ["classic cars", "turbo-charging"]
    assert len(result.tags) == classification.MAX_TAGS
    assert len(set(result.tags)) == len(result.tags)


def test_summary_truncated(app, bedrock):
    bedrock.response = {**GOOD, "summary": "word " * 200}
    result = classification.classify(("t", "c"))
    assert result.ok and len(result.summary) <= classification.MAX_SUMMARY_LEN


def test_disabled_makes_no_call(app, bedrock):
    app.config["AI_ENABLED"] = False
    result = classification.classify(("t", "c"))
    assert result.error == classification.ERR_DISABLED
    assert bedrock.call_count == 0


# --- publishing with AI ----------------------------------------------------

def test_publish_applies_metadata(client, bedrock):
    site = claimed(client, "alice")
    publish(client, title="Cars", body="Turbo rebuild")
    assert site.category == "ObscurityDept"
    assert site.tags == ["classic cars", "turbocharging"]
    assert site.classification_pending is False
    (act,) = activities(site)
    assert act.summary == GOOD["summary"] and not act.is_generic
    assert bedrock.call_count == 1


def test_previous_content_sent_on_second_publish(client, bedrock):
    claimed(client, "alice")
    publish(client, body="first version")
    publish(client, body="second version")
    assert "<previous_content>" not in str(bedrock.calls[0]["messages"])
    second = bedrock.calls[1]["messages"][0]["content"][0]["text"]
    assert "<previous_content>\nTitle: My Page\n\nfirst version" in second


@pytest.mark.parametrize("exc", [
    ReadTimeoutError(endpoint_url="https://example.invalid"),
    ConnectTimeoutError(endpoint_url="https://example.invalid"),
    throttle(),
])
def test_failure_on_republish_keeps_metadata_and_marks_pending(client, bedrock, exc):
    site = claimed(client, "alice")
    publish(client, body="first")
    bedrock.exception = exc
    publish(client, body="second")
    assert site.published_content_md == "second"
    assert site.category == "ObscurityDept"
    assert site.tags == ["classic cars", "turbocharging"]
    assert site.classification_pending is True
    last = activities(site)[-1]
    assert last.is_generic and last.summary == publishing.GENERIC_SUMMARY


def test_failure_on_first_publish_still_publishes(client, bedrock):
    bedrock.exception = ReadTimeoutError(endpoint_url="https://example.invalid")
    site = claimed(client, "alice")
    publish(client, body="hello")
    assert site.is_published and site.classification_pending is True
    (act,) = activities(site)
    assert act.is_generic and act.summary == publishing.FIRST_PUBLISH_SUMMARY


def test_invalid_response_marks_pending(client, bedrock):
    bedrock.response = {**GOOD, "tags": []}
    site = claimed(client, "alice")
    publish(client, body="hello")
    assert site.is_published and site.classification_pending is True
    assert activities(site)[0].is_generic


def test_reclassify_retry_success(client, bedrock):
    bedrock.exception = throttle()
    site = claimed(client, "alice")
    publish(client, body="hello")
    assert site.classification_pending is True

    bedrock.exception = None
    resp = client.post("/homestead/reclassify")
    assert resp.status_code == 302
    assert site.category == "ObscurityDept"
    assert site.tags == ["classic cars", "turbocharging"]
    assert site.classification_pending is False
    (act,) = activities(site)
    assert act.summary == GOOD["summary"] and not act.is_generic


def test_reclassify_failure_changes_nothing(client, bedrock):
    bedrock.exception = throttle()
    site = claimed(client, "alice")
    publish(client, body="hello")
    assert client.post("/homestead/reclassify").status_code == 302
    assert site.classification_pending is True
    assert activities(site)[0].is_generic
    assert len(activities(site)) == 1


def test_reclassify_requires_published(client, bedrock):
    claimed(client, "alice")
    assert client.post("/homestead/reclassify").status_code == 302
    assert bedrock.call_count == 0


# --- no Bedrock calls outside substantive publication ----------------------

def test_customisation_only_publish_makes_no_call(client, bedrock):
    site = claimed(client, "alice")
    publish(client, title="Same", body="Same body")
    assert bedrock.call_count == 1
    publish(client, title="Same", body="Same body", font="Verdana")
    assert bedrock.call_count == 1
    assert len(activities(site)) == 1


def test_viewing_pages_and_ring_makes_no_call(app, client, bedrock):
    from app.services import friendships

    for name in ("alice", "bob", "carol"):
        user_client = app.test_client()
        claimed(user_client, name)
        publish(user_client, body=f"{name} page")
    a, b, c = (
        User.query.filter_by(username=n).one().website
        for n in ("alice", "bob", "carol")
    )
    for requester, target in ((a, b), (b, c)):
        friendships.request_friendship(requester, target)
    for f in Friendship.query.all():
        f.status = "accepted"
    db.session.commit()
    bedrock.calls.clear()

    visitor = as_visitor(client)
    assert visitor.get(public_url(a)).status_code == 200
    assert visitor.get("/").status_code == 200
    for action in ("previous", "next", "random"):
        resp = visitor.get(f"/neighbours/ring/{a.site_number}/{action}")
        assert resp.status_code == 302
    login_as(client, "alice")
    assert client.get("/homestead/edit").status_code == 200
    assert client.get("/neighbours/").status_code == 200
    assert bedrock.call_count == 0
