"""Property 10: applying a tagline stores only the override and respects the custom lock.

**Validates: Requirements 4.6, 4.7, 4.10, 4.14**
"""
import copy
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap, customisation

SETTINGS = settings(max_examples=100, deadline=None)

SOURCES = [
    bannerswap.TAGLINE_SOURCE_DEFAULT,
    bannerswap.TAGLINE_SOURCE_AI,
    bannerswap.TAGLINE_SOURCE_CUSTOM,
]

_text_alphabet = st.characters(
    blacklist_categories=("Cc", "Cs", "Zl", "Zp"), blacklist_characters="\x85"
)
valid_taglines = (
    st.text(_text_alphabet, min_size=1, max_size=60)
    .map(lambda s: " ".join(s.split()))
    .filter(lambda s: 1 <= len(s) <= bannerswap.BANNER_TAGLINE_MAX)
)
stored_taglines = st.one_of(st.just(""), valid_taglines)
titles = st.text(_text_alphabet, min_size=1, max_size=40).filter(lambda s: s.strip())
swatches = st.sampled_from(bannerswap.BANNER_SWATCHES)

customisations = st.fixed_dictionaries({
    "background": st.sampled_from(customisation.OPTIONS["background"]),
    "font": st.sampled_from(customisation.OPTIONS["font"]),
    "colours": st.fixed_dictionaries({"background": swatches, "text": swatches}),
})
valid_banner_configs = st.fixed_dictionaries({
    "title": titles.map(lambda s: " ".join(s.split())[:40] or "x"),
    "colour_bg": swatches,
    "colour_text": swatches,
    "background": st.sampled_from(customisation.OPTIONS["background"]),
    "font": st.sampled_from(customisation.OPTIONS["font"]),
    "icon": st.sampled_from(bannerswap.ICON_OPTIONS),
    "layout": st.sampled_from(bannerswap.LAYOUTS),
    "cta": st.sampled_from(bannerswap.CTA_OPTIONS),
})


@st.composite
def websites(draw):
    return SimpleNamespace(
        id=1,
        title=draw(titles),
        customisation=draw(customisations),
        is_published=False,
        published_title=None,
        published_customisation=None,
        banner_config=draw(st.one_of(st.none(), valid_banner_configs)),
        tagline_source=draw(st.sampled_from(SOURCES)),
        stored_tagline=draw(stored_taglines),
    )


def _snapshot(site):
    return (
        copy.deepcopy(site.banner_config),
        site.tagline_source,
        site.stored_tagline,
    )


@SETTINGS
@given(websites(), valid_taglines)
def test_apply_tagline_respects_custom_lock_and_never_touches_config(site, tagline):
    config_before, source_before, stored_before = _snapshot(site)
    derived_before = bannerswap.derive_defaults(site)

    result = bannerswap.apply_tagline(site, tagline)

    # banner_config is never created or modified (including None).
    assert site.banner_config == config_before
    assert (site.banner_config is None) == (config_before is None)

    if source_before == bannerswap.TAGLINE_SOURCE_CUSTOM:
        assert result is False
        assert site.tagline_source == bannerswap.TAGLINE_SOURCE_CUSTOM
        assert site.stored_tagline == stored_before
    else:
        assert result is True
        assert site.tagline_source == bannerswap.TAGLINE_SOURCE_AI
        assert site.stored_tagline == tagline

    # Derived defaults still follow the Homestead's saved customisation.
    assert bannerswap.derive_defaults(site) == derived_before
    if config_before is None:
        config, shown = bannerswap.effective_config(site)
        assert config == derived_before
        assert config["title"] == derived_before["title"]
        assert config["colour_bg"] == site.customisation["colours"]["background"]
        assert config["colour_text"] == site.customisation["colours"]["text"]
        assert config["font"] == site.customisation["font"]
        assert config["background"] == site.customisation["background"]
        assert shown == (site.stored_tagline or bannerswap.DEFAULT_TAGLINE)
