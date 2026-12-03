"""Property 5: Saving tagline text follows one rule set.

**Validates: Requirements 3.7, 3.8, 3.9, 3.10**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap

SOURCES = ("default", "ai", "custom")

# Plain text without control characters, short enough to be a valid tagline.
plain_text = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "P", "S"), max_codepoint=0x2FFF)
    | st.just(" "),
    max_size=bannerswap.BANNER_TAGLINE_MAX,
)


def normalise(text):
    return " ".join(text.split())


def make_site(stored, source):
    return SimpleNamespace(stored_tagline=stored, tagline_source=source)


@st.composite
def site_and_submission(draw):
    stored = normalise(draw(plain_text))
    source = draw(st.sampled_from(SOURCES))
    padding = st.sampled_from(["", " ", "  ", "\t", "\n"])
    kind = draw(st.sampled_from(["default", "stored", "other"]))
    if kind == "default":
        text = bannerswap.DEFAULT_TAGLINE
    elif kind == "stored":
        text = stored
    else:
        text = draw(plain_text)
    # Extra surrounding whitespace must be normalised away.
    submitted = draw(padding) + text + draw(padding)
    return stored, source, submitted


@settings(max_examples=200, deadline=None)
@given(site_and_submission())
def test_save_tagline_follows_one_rule_set(case):
    stored, source, submitted = case
    site = make_site(stored, source)
    text = normalise(submitted)

    bannerswap.save_tagline(site, submitted)

    if text == bannerswap.DEFAULT_TAGLINE:
        assert site.tagline_source == "default"
        assert site.stored_tagline == ""
    elif text == stored:
        assert site.tagline_source == source
        assert site.stored_tagline == stored
    else:
        assert site.stored_tagline == text
        assert site.tagline_source == "custom"


@settings(max_examples=100, deadline=None)
@given(plain_text, st.sampled_from(SOURCES))
def test_reset_tagline_restores_default(stored, source):
    site = make_site(normalise(stored), source)
    bannerswap.reset_tagline(site)
    assert site.tagline_source == "default"
    assert site.stored_tagline == ""
