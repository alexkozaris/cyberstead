"""Homestead customisation: option catalogue, defaults and validation.

This module is the single source of truth for what a Webmaster may choose.
Templates, the editor JSON blob and make-it-worse.js all read from it.
Only values from the catalogue or a strict hex colour ever reach rendering.
"""

import copy
import re

HEX_COLOUR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")

MARQUEE_MAX_LENGTH = 120
MAX_DECORATIONS = 5
MAX_BADGES = 6

COLOUR_KEYS = ("background", "text", "heading", "link", "visited")

# Font name -> CSS font-family stack (with system fallbacks).
FONT_STACKS = {
    "Comic Sans MS": '"Comic Sans MS", "Comic Sans", cursive',
    "Times New Roman": '"Times New Roman", Times, serif',
    "Arial": "Arial, Helvetica, sans-serif",
    "Courier New": '"Courier New", Courier, monospace',
    "Verdana": "Verdana, Geneva, sans-serif",
    "Impact": 'Impact, "Arial Black", sans-serif',
    "Georgia": "Georgia, serif",
    "Trebuchet MS": '"Trebuchet MS", Helvetica, sans-serif',
}

# Historical palettes: convenience presets that fill the five colour fields.
PALETTES = {
    "green-on-black": {
        "background": "#000000", "text": "#00ff00", "heading": "#33ff33",
        "link": "#00ffff", "visited": "#ff00ff",
    },
    "yellow-on-blue": {
        "background": "#000080", "text": "#ffff00", "heading": "#ffffff",
        "link": "#00ffff", "visited": "#ff99ff",
    },
    "cyan-on-purple": {
        "background": "#330066", "text": "#00ffff", "heading": "#ffff66",
        "link": "#ff99ff", "visited": "#99ff99",
    },
    "red-on-yellow": {
        "background": "#ffff66", "text": "#990000", "heading": "#ff0000",
        "link": "#0000cc", "visited": "#660066",
    },
    "starfield-white": {
        "background": "#000000", "text": "#ffffff", "heading": "#ffff00",
        "link": "#66ccff", "visited": "#cc99ff",
    },
    "blue-links-on-grey": {
        "background": "#c0c0c0", "text": "#000000", "heading": "#000080",
        "link": "#0000ee", "visited": "#551a8b",
    },
    "pink-and-purple": {
        "background": "#ff66cc", "text": "#330033", "heading": "#660099",
        "link": "#6600cc", "visited": "#990066",
    },
    "black-on-white": {
        "background": "#ffffff", "text": "#000000", "heading": "#000000",
        "link": "#0000ee", "visited": "#551a8b",
    },
}

OPTIONS = {
    "background": [
        "solid", "starfield", "flames", "checkerboard", "brick", "marble",
        "brushed-metal", "clouds", "circuit-board", "neon-geometry",
        "rainbow-gradient", "paw-prints",
    ],
    "font": list(FONT_STACKS),
    "palette": list(PALETTES),
    "banner": [
        "none", "construction", "permanent", "warning-sign", "cones",
        "flashing-notice", "workers",
    ],
    "divider": ["none", "rainbow", "metallic", "stars", "flames", "stripes", "bevel"],
    "decorations": [
        "spinning-globe", "spinning-cd", "animated-envelope", "dancing-baby-robot",
        "fire", "flying-saucer", "rotating-computer", "sparkling-stars",
        "animated-arrow", "spinning-question-mark",
    ],
    "badges": [
        "built-with-kiro", "best-viewed-800x600", "made-for-the-www",
        "best-viewed-in-a-web-browser", "ai-ready", "y2k-compliant",
        "optimized-for-56k", "valid-html-4", "permanently-under-construction",
        "artificially-intelligent",
    ],
    "counter": ["off", "digital", "mechanical"],
    "webring_panel": [True, False],
    "guestbook": [True, False],
}

DEFAULTS = {
    "background": "solid",
    "font": "Times New Roman",
    "colours": dict(PALETTES["black-on-white"]),
    "banner": "none",
    "divider": "none",
    "decorations": [],
    "badges": [],
    "counter": "digital",
    "marquee": "",
    "webring_panel": True,
    "guestbook": False,
}

_ENUM_KEYS = ("background", "font", "banner", "divider", "counter")
_LIST_KEYS = {"decorations": MAX_DECORATIONS, "badges": MAX_BADGES}
_BOOL_KEYS = ("webring_panel", "guestbook")
_ALLOWED_KEYS = set(DEFAULTS)


def default_customisation():
    """Return a fresh copy of the default (readable) customisation."""
    return copy.deepcopy(DEFAULTS)


def catalogue():
    """Return a JSON-serialisable catalogue for the editor and Make It Worse."""
    return {
        "options": copy.deepcopy(OPTIONS),
        "palettes": copy.deepcopy(PALETTES),
        "font_stacks": dict(FONT_STACKS),
        "defaults": default_customisation(),
        "limits": {
            "marquee": MARQUEE_MAX_LENGTH,
            "decorations": MAX_DECORATIONS,
            "badges": MAX_BADGES,
        },
    }


def font_stack(font):
    """CSS font-family for a validated font name (falls back to the default)."""
    return FONT_STACKS.get(font, FONT_STACKS[DEFAULTS["font"]])


def _validate_colours(value, errors):
    if not isinstance(value, dict):
        errors["colours"] = "Colours must be an object."
        return None
    clean = dict(DEFAULTS["colours"])
    for key, colour in value.items():
        if key not in COLOUR_KEYS:
            errors[f"colours.{key}"] = "Unknown colour field."
        elif not isinstance(colour, str) or not HEX_COLOUR_RE.match(colour):
            errors[f"colours.{key}"] = "Colour must look like #rrggbb."
        else:
            clean[key] = colour.lower()
    return clean


def _validate_list(key, value, cap, errors):
    if not isinstance(value, (list, tuple)):
        errors[key] = "Must be a list."
        return None
    allowed = OPTIONS[key]
    clean = []
    for item in value:
        if not isinstance(item, str) or item not in allowed:
            errors[key] = "Contains an unsupported choice."
            return None
        if item not in clean:  # de-duplicate, keep order
            clean.append(item)
    if len(clean) > cap:
        errors[key] = f"At most {cap} choices allowed."
        return None
    return clean


def _validate_marquee(value, errors):
    if not isinstance(value, str):
        errors["marquee"] = "Marquee text must be text."
        return None
    text = value.strip()
    if _CONTROL_CHARS_RE.search(text):
        errors["marquee"] = "Marquee text contains control characters."
        return None
    if len(text) > MARQUEE_MAX_LENGTH:
        errors["marquee"] = f"Marquee text is limited to {MARQUEE_MAX_LENGTH} characters."
        return None
    return text


def validate(data):
    """Validate customisation input.

    Returns ``(clean, errors)``. ``errors`` maps field name to a message. When
    ``errors`` is non-empty the caller must reject the whole change; ``clean``
    is then only a best-effort value and must not be persisted. Missing keys
    take their default. Unknown keys are errors.
    """
    errors = {}
    if not isinstance(data, dict):
        return default_customisation(), {"customisation": "Customisation must be an object."}

    clean = default_customisation()

    for key in data:
        if key not in _ALLOWED_KEYS:
            errors[str(key)[:40]] = "Unknown option."

    for key in _ENUM_KEYS:
        if key in data:
            value = data[key]
            if not isinstance(value, str) or value not in OPTIONS[key]:
                errors[key] = "Unsupported choice."
            else:
                clean[key] = value

    if "colours" in data:
        colours = _validate_colours(data["colours"], errors)
        if colours is not None:
            clean["colours"] = colours

    for key, cap in _LIST_KEYS.items():
        if key in data:
            items = _validate_list(key, data[key], cap, errors)
            if items is not None:
                clean[key] = items

    if "marquee" in data:
        text = _validate_marquee(data["marquee"], errors)
        if text is not None:
            clean["marquee"] = text

    for key in _BOOL_KEYS:
        if key in data:
            if isinstance(data[key], bool):
                clean[key] = data[key]
            else:
                errors[key] = "Must be true or false."

    return clean, errors
