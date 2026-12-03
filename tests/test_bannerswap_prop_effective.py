"""Property 3: effective configuration falls back to Derived_Defaults and
applies the Stored_Tagline on top.

**Validates: Requirements 2.8, 2.9, 2.11, 2.12**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap, customisation

_PLAIN = st.text(
    alphabet=st.characters(min_codepoint=32, max_codepoint=126), min_size=1, max_size=40
).filter(lambda s: s.strip())
_TAGLINES = st.one_of(
    st.just(""),
    st.text(
        alphabet=st.characters(min_codepoint=33, max_codepoint=126), min_size=1, max_size=60
    ),
)
_HEX = st.from_regex(r"#[0-9a-f]{6}", fullmatch=True)


def _normalise(text):
    """Whitespace-normalised, <= 40 chars, as validate_config would return it."""
    return " ".join(" ".join(text.split())[:40].split()) or "x"


@st.composite
def valid_configs(draw):
    return {
        "title": _normalise(draw(_PLAIN)),
        "colour_bg": draw(st.sampled_from(bannerswap.BANNER_SWATCHES)),
        "colour_text": draw(st.sampled_from(bannerswap.BANNER_SWATCHES)),
        "background": draw(st.sampled_from(customisation.OPTIONS["background"])),
        "font": draw(st.sampled_from(customisation.OPTIONS["font"])),
        "icon": draw(st.sampled_from(bannerswap.ICON_OPTIONS)),
        "layout": draw(st.sampled_from(bannerswap.LAYOUTS)),
        "cta": draw(st.sampled_from(bannerswap.CTA_OPTIONS)),
    }


@st.composite
def customisations(draw):
    # Colours deliberately need not be Banner_Swatches (Assumption 10).
    return {
        "colours": {"background": draw(_HEX), "text": draw(_HEX)},
        "background": draw(st.sampled_from(customisation.OPTIONS["background"])),
        "font": draw(st.sampled_from(customisation.OPTIONS["font"])),
    }


@st.composite
def invalid_configs(draw):
    cfg = draw(valid_configs())
    kind = draw(st.sampled_from(["colour", "cta", "unknown", "missing", "not-dict"]))
    if kind == "colour":
        cfg["colour_bg"] = "#123456" if "#123456" not in bannerswap.BANNER_SWATCHES else "red"
    elif kind == "cta":
        cfg["cta"] = "BUY NOW"
    elif kind == "unknown":
        cfg["tagline"] = "sneaky"
    elif kind == "missing":
        del cfg["layout"]
    else:
        return ["not", "a", "dict"]
    return cfg


def _site(config, custom, title, stored, published):
    return SimpleNamespace(
        is_published=published,
        title=title,
        published_title=title,
        customisation=custom,
        published_customisation=custom,
        banner_config=config,
        stored_tagline=stored,
    )


def _expected_defaults(custom, title):
    return {
        "title": " ".join(title.split())[:40],
        "colour_bg": custom["colours"]["background"],
        "colour_text": custom["colours"]["text"],
        "background": custom["background"],
        "font": custom["font"],
        "icon": "none",
        "layout": "classic",
        "cta": "CLICK HERE!",
        "animation": "none",
    }


@settings(max_examples=100, deadline=None)
@given(
    custom=customisations(),
    title=_PLAIN,
    stored=_TAGLINES,
    published=st.booleans(),
    bad=st.one_of(st.none(), invalid_configs()),
)
def test_missing_or_invalid_config_uses_derived_defaults(custom, title, stored, published, bad):
    site = _site(bad, custom, title, stored, published)
    config, tagline = bannerswap.effective_config(site)
    assert config == bannerswap.derive_defaults(site)
    assert config == _expected_defaults(custom, title)
    assert tagline == (stored or bannerswap.DEFAULT_TAGLINE)


@settings(max_examples=100, deadline=None)
@given(
    saved=valid_configs(),
    custom=customisations(),
    title=_PLAIN,
    stored=_TAGLINES,
)
def test_valid_saved_config_is_used_with_stored_tagline_on_top(saved, custom, title, stored):
    site = _site(dict(saved), custom, title, stored, True)
    config, tagline = bannerswap.effective_config(site)
    assert config == saved
    assert tagline == (stored or bannerswap.DEFAULT_TAGLINE)


@settings(max_examples=100, deadline=None)
@given(
    first=customisations(),
    second=customisations(),
    title=_PLAIN,
    stored=_TAGLINES,
)
def test_derived_config_follows_customisation_and_tagline_is_untouched(
    first, second, title, stored
):
    site = _site(None, first, title, stored, True)
    config_a, tagline_a = bannerswap.effective_config(site)
    site.customisation = site.published_customisation = second
    config_b, tagline_b = bannerswap.effective_config(site)

    assert config_a == _expected_defaults(first, title)
    assert config_b == _expected_defaults(second, title)
    assert site.banner_config is None  # no Banner_Config is created
    assert tagline_a == tagline_b == (stored or bannerswap.DEFAULT_TAGLINE)
