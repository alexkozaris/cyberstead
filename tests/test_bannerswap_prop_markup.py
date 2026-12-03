"""Property 16: Banner markup renders validated content as escaped text.

**Validates: Requirements 6.4, 6.5, 6.6, 6.8, 6.9, 6.10, 6.11**
"""
import pytest
from hypothesis import given, settings, strategies as st
from markupsafe import escape

from app.services import bannerswap, customisation

_IMPORT = (
    '{% from "homestead/components/components.html" import '
    "bannerswap_banner, house_banner %}"
)

# Include markup-significant characters so escaping is really exercised.
_text = st.text(
    alphabet=st.sampled_from(list("abcXYZ019 <>&\"'/=;:!#")), min_size=1, max_size=40
).filter(lambda s: s.strip())

_configs = st.fixed_dictionaries({
    "title": _text,
    "colour_bg": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "colour_text": st.sampled_from(bannerswap.BANNER_SWATCHES),
    "background": st.sampled_from(list(customisation.OPTIONS["background"])),
    "font": st.sampled_from(list(customisation.OPTIONS["font"])),
    "icon": st.sampled_from(bannerswap.ICON_OPTIONS),
    "layout": st.sampled_from(bannerswap.LAYOUTS),
    "cta": st.sampled_from(bannerswap.CTA_OPTIONS),
})


@pytest.fixture(scope="module")
def flask_app(tmp_path_factory):
    from app import create_app
    from config import TestConfig

    path = tmp_path_factory.mktemp("markup") / "test.db"

    class _Config(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"

    return create_app(_Config)


def _render(app, macro_call):
    with app.test_request_context("/"):
        return app.jinja_env.from_string(_IMPORT + "{{ " + macro_call + " }}").render(
            data=_render.data
        )


@settings(max_examples=100, deadline=None)
@given(
    config=_configs,
    tagline=_text,
    site_number=st.integers(min_value=1, max_value=9999),
    neighbourhood=st.sampled_from(["QuarterMile", "MoshPit", "ObscurityDept"]),
)
def test_bannerswap_banner_markup(flask_app, config, tagline, site_number, neighbourhood):
    clean, errors = bannerswap.validate_config(config)
    assert errors == {}
    tagline, error = bannerswap.validate_tagline(tagline)
    assert error is None
    url = f"/{neighbourhood}/{site_number:04d}/"
    _render.data = {
        "config": clean,
        "tagline": tagline,
        "url": url,
        "site_number": site_number,
        "neighbourhood": neighbourhood,
        "font_css": customisation.font_stack(clean["font"]),
    }
    html = _render(flask_app, "bannerswap_banner(data)")

    number = f"{site_number:04d}"
    title = str(escape(clean["title"]))
    # Escaped text, never raw markup injected from user text.
    assert f'<span class="bannerswap-title">{title}</span>' in html
    assert f'<span class="bannerswap-tagline">{escape(tagline)}</span>' in html
    # No user-supplied angle bracket survives unescaped in the visible text.
    assert "&lt;" in html or "<" not in (clean["title"] + tagline)
    assert neighbourhood in html and number in html
    # Link and accessible name.
    assert f'href="{url}"' in html
    label = html.split('aria-label="', 1)[1].split('"', 1)[0]
    assert title in label and number in label
    # Call to action.
    if clean["cta"] == "none":
        assert "bannerswap-cta" not in html
    else:
        assert f'<span class="bannerswap-cta" aria-hidden="true">{escape(clean["cta"])}</span>' in html


def test_house_banner_markup(flask_app):
    _render.data = {"house": True}
    with flask_app.test_request_context("/"):
        from flask import url_for

        portal = url_for("portal.index")
    html = _render(flask_app, "house_banner(data)")
    assert "CYBERSTEAD" in html
    assert ">CLICK HERE!</span>" in html
    assert f'href="{portal}"' in html
    label = html.split('aria-label="', 1)[1].split('"', 1)[0]
    assert "Cyberstead" in label
