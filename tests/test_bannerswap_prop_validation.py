"""Property 1: Banner_Config validation accepts valid input and never persists on rejection.

**Validates: Requirements 2.2, 2.3, 2.4, 2.5, 2.6, 2.7**
"""
import copy
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap, customisation

SETTINGS = settings(max_examples=100, deadline=None)

# Plain text without control characters, already whitespace-normalised so the
# output equals the input.
_safe_chars = st.characters(
    blacklist_categories=("Cc", "Cs", "Zl", "Zp", "Zs"),
    blacklist_characters="\x7f",
)
titles = st.text(_safe_chars, min_size=1, max_size=bannerswap.BANNER_TITLE_MAX)

valid_configs = st.fixed_dictionaries({
    "title": titles,
    "colour_bg": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "colour_text": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "background": st.sampled_from(customisation.OPTIONS["background"]),
    "font": st.sampled_from(customisation.OPTIONS["font"]),
    "icon": st.sampled_from(bannerswap.ICON_OPTIONS),
    "layout": st.sampled_from(bannerswap.LAYOUTS),
    "cta": st.sampled_from(bannerswap.CTA_OPTIONS),
})


def save_like_route(website, data):
    """Mimic the save path: persist only when validation returns no errors."""
    clean, errors = bannerswap.validate_config(data)
    if errors:
        return errors
    website.banner_config = clean
    return {}


@SETTINGS
@given(valid_configs)
def test_valid_config_accepted_unchanged(config):
    clean, errors = bannerswap.validate_config(config)
    assert errors == {}
    assert clean == config


# --- Rejections ---------------------------------------------------------

bad_colours = st.one_of(
    st.from_regex(r"#[0-9a-fA-F]{6}", fullmatch=True),
    st.text(max_size=12),
).filter(lambda c: c not in bannerswap.BANNER_SWATCHES)

bad_choice = st.text(max_size=20)

unknown_keys = st.text(min_size=1, max_size=15).filter(
    lambda k: k not in bannerswap.CONFIG_KEYS
)

bad_titles = st.one_of(
    st.just(""),
    st.just("   "),
    st.text(_safe_chars, min_size=bannerswap.BANNER_TITLE_MAX + 1, max_size=80),
    st.sampled_from(["bad\x00title", "bell\x07", "esc\x1btitle", "del\x7ftitle"]),
    st.integers(),
    st.none(),
)


@st.composite
def invalid_configs(draw):
    config = draw(valid_configs)
    kind = draw(st.sampled_from(
        ["unknown_key", "bad_colour", "bad_choice", "bad_cta", "bad_title", "missing_key"]
    ))
    if kind == "unknown_key":
        key = draw(unknown_keys)
        config[key] = draw(st.text(max_size=10))
    elif kind == "bad_colour":
        config[draw(st.sampled_from(["colour_bg", "colour_text"]))] = draw(bad_colours)
    elif kind == "bad_choice":
        field = draw(st.sampled_from(["background", "font", "icon", "layout"]))
        allowed = {
            "background": customisation.OPTIONS["background"],
            "font": customisation.OPTIONS["font"],
            "icon": bannerswap.ICON_OPTIONS,
            "layout": bannerswap.LAYOUTS,
        }[field]
        config[field] = draw(bad_choice.filter(lambda v: v not in allowed))
    elif kind == "bad_cta":
        config["cta"] = draw(bad_choice.filter(lambda v: v not in bannerswap.CTA_OPTIONS))
    elif kind == "bad_title":
        config["title"] = draw(bad_titles)
    else:
        del config[draw(st.sampled_from(bannerswap.CONFIG_KEYS))]
    return config


@SETTINGS
@given(invalid_configs())
def test_invalid_config_rejected_and_never_persisted(config):
    original = copy.deepcopy(config)
    sentinel = {"title": "Stored", "cta": "GO!"}
    website = SimpleNamespace(banner_config=copy.deepcopy(sentinel))

    errors = save_like_route(website, config)

    assert errors, f"expected rejection for {config!r}"
    assert website.banner_config == sentinel
    assert config == original  # input is not mutated


@SETTINGS
@given(valid_configs, st.text(min_size=1, max_size=10).filter(
    lambda k: k not in bannerswap.CONFIG_KEYS))
def test_unknown_key_rejects_whole_submission(config, key):
    config[key] = "x"
    clean, errors = bannerswap.validate_config(config)
    assert errors
    assert key[:40] in errors


@SETTINGS
@given(valid_configs)
def test_tagline_key_is_rejected(config):
    config["tagline"] = "Sneaky"
    _, errors = bannerswap.validate_config(config)
    assert "tagline" in errors
