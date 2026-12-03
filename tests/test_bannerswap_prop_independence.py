"""Property 9: tagline validity is independent of tags and summary validity.

**Validates: Requirements 4.5, 4.11**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap, classification

from conftest import StubBedrock

SETTINGS = settings(max_examples=100, deadline=None)

SOURCES = [
    bannerswap.TAGLINE_SOURCE_DEFAULT,
    bannerswap.TAGLINE_SOURCE_AI,
    bannerswap.TAGLINE_SOURCE_CUSTOM,
]

_MISSING = object()

valid_tags = st.lists(
    st.sampled_from(["classic cars", "turbocharging", "astronomy", "retro gaming", "cats"]),
    min_size=1, max_size=5,
)
invalid_tags = st.one_of(
    st.none(),
    st.integers(),
    st.text(max_size=10),
    st.just([]),
    st.lists(st.one_of(st.integers(), st.none(), st.just("x"), st.just("!!")), max_size=4),
    st.just(_MISSING),
)
tags_values = st.one_of(valid_tags.map(lambda t: (True, t)), invalid_tags.map(lambda t: (False, t)))

valid_summaries = st.sampled_from(["Added a section about turbos.", "A page about cats."])
invalid_summaries = st.one_of(
    st.none(), st.integers(), st.just(""), st.just("   "), st.just(_MISSING),
)
summary_values = st.one_of(
    valid_summaries.map(lambda s: (True, s)), invalid_summaries.map(lambda s: (False, s)),
)

# Taglines: missing, wrong type, empty, too long, control characters, or fine.
tagline_values = st.one_of(
    st.just(_MISSING),
    st.none(),
    st.integers(),
    st.lists(st.text(max_size=5), max_size=2),
    st.text(max_size=120),
    st.just(""),
    st.just("x" * 61),
    st.just("bad\x00tagline"),
    st.just("Hot rods, hot deals!"),
)


def _build(tags, summary, tagline):
    data = {}
    if tags is not _MISSING:
        data["tags"] = tags
    if summary is not _MISSING:
        data["summary"] = summary
    if tagline is not _MISSING:
        data["tagline"] = tagline
    return data


@SETTINGS
@given(tags_values, summary_values, tagline_values)
def test_ok_depends_only_on_tags_and_summary(tags_case, summary_case, tagline):
    tags_ok, tags = tags_case
    summary_ok, summary = summary_case

    with_tagline = classification.validate_response(_build(tags, summary, tagline))
    without_tagline = classification.validate_response(_build(tags, summary, _MISSING))

    assert with_tagline.ok == (tags_ok and summary_ok)
    assert with_tagline.ok == without_tagline.ok
    if with_tagline.ok:
        assert with_tagline.tags == without_tagline.tags
        assert with_tagline.summary == without_tagline.summary
    else:
        assert with_tagline.tagline is None
    # Any tagline that survives is valid plain text within the limit.
    if with_tagline.tagline is not None:
        assert 1 <= len(with_tagline.tagline) <= classification.MAX_TAGLINE_LEN


@st.composite
def sites(draw):
    return SimpleNamespace(
        banner_config=draw(st.one_of(st.none(), st.just({"title": "x"}))),
        tagline_source=draw(st.sampled_from(SOURCES)),
        stored_tagline=draw(st.one_of(st.just(""), st.just("Old tagline!"))),
    )


@SETTINGS
@given(sites(), tags_values, summary_values, tagline_values)
def test_missing_or_invalid_tagline_leaves_stored_tagline_unchanged(
    site, tags_case, summary_case, tagline
):
    _, tags = tags_case
    _, summary = summary_case
    result = classification.validate_response(_build(tags, summary, tagline))
    before = (site.banner_config, site.tagline_source, site.stored_tagline)

    # Mirror publishing: a tagline is only applied when the result is ok.
    if result.ok:
        bannerswap.apply_tagline(site, result.tagline)

    if result.tagline is None:
        assert (site.banner_config, site.tagline_source, site.stored_tagline) == before


@SETTINGS
@given(sites(), st.one_of(st.none(), st.just(""), st.just("   "), st.just("x" * 61),
                          st.just("bad\x00"), st.integers()))
def test_apply_tagline_with_invalid_value_is_a_no_op(site, tagline):
    before = (site.banner_config, site.tagline_source, site.stored_tagline)
    assert bannerswap.apply_tagline(site, tagline) is False
    assert (site.banner_config, site.tagline_source, site.stored_tagline) == before


def test_classifier_failure_yields_no_tagline_and_apply_is_skipped(app):
    app.config["AI_ENABLED"] = True
    app.config["BEDROCK_MODEL_ID"] = "test-model"
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: StubBedrock(exception=RuntimeError("down"))

    result = classification.classify(("Title", "Body"), None, want_tagline=True)

    assert result.ok is False
    assert result.tagline is None

    site = SimpleNamespace(
        banner_config=None, tagline_source="ai", stored_tagline="Kept tagline"
    )
    if result.ok:  # publishing only applies a tagline after a successful classify
        bannerswap.apply_tagline(site, result.tagline)
    assert (site.tagline_source, site.stored_tagline) == ("ai", "Kept tagline")
    assert site.banner_config is None
