"""Property 2: Banner_Config validation is idempotent.

**Validates: Requirements 2.10**
"""
from hypothesis import given, settings, strategies as st

from app.services import bannerswap

# Titles include arbitrary whitespace so normalisation is exercised; some
# generated titles are invalid (empty, too long) and are filtered out below.
_titles = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",)), min_size=0, max_size=60
)

_configs = st.fixed_dictionaries({
    "title": _titles,
    "colour_bg": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "colour_text": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "background": st.sampled_from(
        list(bannerswap.customisation.OPTIONS["background"])
    ),
    "font": st.sampled_from(list(bannerswap.customisation.OPTIONS["font"])),
    "icon": st.sampled_from(bannerswap.ICON_OPTIONS),
    "layout": st.sampled_from(bannerswap.LAYOUTS),
    "cta": st.sampled_from(bannerswap.CTA_OPTIONS),
})


@settings(max_examples=200, deadline=None)
@given(_configs)
def test_validate_config_is_idempotent(config):
    clean, errors = bannerswap.validate_config(config)
    if errors:
        # Only valid input is in scope; the invalid-title cases are skipped.
        assert set(errors) == {"title"}
        return

    clean_again, errors_again = bannerswap.validate_config(clean)

    assert errors_again == {}
    assert clean_again == clean
