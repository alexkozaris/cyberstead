"""Tests for homestead customisation validation."""

import pytest
from jinja2 import Environment

from app.services import customisation as c


def test_defaults_are_valid():
    clean, errors = c.validate(c.default_customisation())
    assert errors == {}
    assert clean == c.default_customisation()


def test_empty_input_gets_defaults():
    clean, errors = c.validate({})
    assert errors == {} and clean == c.default_customisation()


def test_accepts_valid_full_input():
    data = {
        "background": "starfield",
        "font": "Comic Sans MS",
        "colours": {"background": "#000000", "text": "#00FF00"},
        "banner": "construction",
        "divider": "rainbow",
        "decorations": ["spinning-globe", "fire", "fire"],
        "badges": ["built-with-kiro"],
        "counter": "mechanical",
        "marquee": "  Welcome to my page!  ",
        "webring_panel": False,
        "guestbook": True,
    }
    clean, errors = c.validate(data)
    assert errors == {}
    assert clean["colours"]["text"] == "#00ff00"
    assert clean["colours"]["link"] == c.DEFAULTS["colours"]["link"]
    assert clean["decorations"] == ["spinning-globe", "fire"]
    assert clean["marquee"] == "Welcome to my page!"
    assert clean["guestbook"] is True and clean["webring_panel"] is False


@pytest.mark.parametrize("data,key", [
    ("nope", "customisation"),
    ({"background": "photo-of-my-cat"}, "background"),
    ({"font": "Papyrus"}, "font"),
    ({"banner": 3}, "banner"),
    ({"unknown": 1}, "unknown"),
    ({"colours": "red"}, "colours"),
    ({"colours": {"text": "red"}}, "colours.text"),
    ({"colours": {"text": "#fff"}}, "colours.text"),
    ({"colours": {"text": "url(javascript:alert(1))"}}, "colours.text"),
    ({"colours": {"text": "#00ff00;background:red"}}, "colours.text"),
    ({"colours": {"border": "#000000"}}, "colours.border"),
    ({"decorations": "fire"}, "decorations"),
    ({"decorations": ["<script>"]}, "decorations"),
    ({"decorations": list(c.OPTIONS["decorations"][:c.MAX_DECORATIONS]) + ["x"]}, "decorations"),
    ({"badges": c.OPTIONS["badges"][:c.MAX_BADGES + 1]}, "badges"),
    ({"webring_panel": "yes"}, "webring_panel"),
    ({"guestbook": 1}, "guestbook"),
    ({"marquee": 5}, "marquee"),
])
def test_rejects_invalid(data, key):
    _, errors = c.validate(data)
    assert key in errors


def test_marquee_kept_as_plain_text_within_limit():
    text = "<b>hi</b> & \"quotes\""
    clean, errors = c.validate({"marquee": text})
    assert errors == {} and clean["marquee"] == text  # stored raw, escaped at render
    _, errors = c.validate({"marquee": "x" * c.MARQUEE_MAX_LENGTH})
    assert errors == {}
    _, errors = c.validate({"marquee": "x" * (c.MARQUEE_MAX_LENGTH + 1)})
    assert "marquee" in errors


@pytest.mark.parametrize("ch", ["\x00", "\n", "\t", "\x1b", "\x7f", "\u2028"])
def test_marquee_rejects_control_characters(ch):
    _, errors = c.validate({"marquee": f"a{ch}b"})
    assert "marquee" in errors


def test_marquee_autoescaped_by_jinja():
    env = Environment(autoescape=True)
    out = env.from_string("<div class='marquee'>{{ m }}</div>").render(
        m='<script>alert(1)</script>')
    assert "<script>" not in out and "&lt;script&gt;" in out


def test_font_stack_fallback():
    assert "Comic Sans" in c.font_stack("Comic Sans MS")
    assert c.font_stack("bogus") == c.FONT_STACKS["Times New Roman"]


def test_all_palettes_are_valid_hex():
    for palette in c.PALETTES.values():
        clean, errors = c.validate({"colours": palette})
        assert errors == {}
