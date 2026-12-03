"""Property 7: the want-tagline condition exactly controls the request shape.

**Validates: Requirements 4.2, 4.3**
"""
from hypothesis import HealthCheck, given, settings, strategies as st

from app.extensions import db
from app.models import User, Website
from app.services import classification, publishing
from tests.conftest import StubBedrock

TITLE = "Tony's Turbo Garage"
CONTENT = "Rebuilding a turbocharger on a 1987 hatchback."


def _site():
    user = User(username="prop7user", password_hash="x")
    site = Website(
        owner=user, site_number=7007, category="QuarterMile",
        title=TITLE, content_md=CONTENT, customisation={},
    )
    db.session.add_all([user, site])
    db.session.commit()
    return site


def _baseline_request(app):
    """The request classify() builds when no tagline is wanted."""
    stub = StubBedrock()
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: stub
    classification.classify((TITLE, CONTENT), None, want_tagline=False)
    assert stub.call_count == 1
    return stub.calls[0]


@settings(
    max_examples=50,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    auto=st.booleans(),
    source=st.sampled_from(["default", "ai", "custom"]),
    path=st.sampled_from(["publish", "reclassify"]),
)
def test_want_tagline_controls_request_shape(app, auto, source, path):
    app.config["AI_ENABLED"] = True
    app.config["BEDROCK_MODEL_ID"] = "test-model"
    baseline = _baseline_request(app)

    site = db.session.get(Website, 1) or _site()
    site.bannerswap_auto_tagline = auto
    site.tagline_source = source
    site.stored_tagline = "Kept as is" if source == "custom" else ""
    site.title = TITLE
    site.content_md = CONTENT
    site.published_title = None
    site.published_content_md = None
    site.is_published = False
    db.session.commit()

    if path == "reclassify":
        site.published_title = TITLE
        site.published_content_md = CONTENT
        site.is_published = True
        db.session.commit()

    stub = StubBedrock()
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: stub
    if path == "publish":
        assert publishing.publish(site).ok
    else:
        assert publishing.reclassify(site)

    assert stub.call_count == 1
    request = stub.calls[0]

    wanted = auto and source != "custom"
    assert request["system"][0]["text"] == classification.build_system_prompt(wanted)
    asks_for_tagline = request["system"][0]["text"] != baseline["system"][0]["text"]
    assert asks_for_tagline == wanted
    if wanted:
        assert '"tagline"' in request["system"][0]["text"]
    else:
        # Identical to the request built without a tagline.
        assert request == baseline
        assert "tagline" not in request["system"][0]["text"]
    # The user message never depends on the condition.
    assert request["messages"] == baseline["messages"]
