"""BannerSwap: optional banner exchange between published Homesteads.

Pure, deterministic helpers (no Bedrock, no network, no persistence of counts).
Randomness is injected through a Random_Source so tests can control it.
"""
import random
import re
from dataclasses import dataclass
from typing import Optional, Protocol

from . import customisation, recommendations

BANNER_TITLE_MAX = 40
BANNER_TAGLINE_MAX = 60
DEFAULT_TAGLINE = "No advertisers. Just neighbours."
HOUSE_BANNER_CHANCE = 0.20
NEIGHBOUR_WEIGHT_FACTOR = 0.25  # Req 9.1: known Neighbours stay selectable, just rarer
LAYOUTS = ("classic", "stacked", "badge-left")
CTA_OPTIONS = ("CLICK HERE!", "GO!", "NEW!", "NOW!", "none")
DEFAULT_CTA = "CLICK HERE!"
BANNER_SWATCHES = tuple(sorted({
    colour for palette in customisation.PALETTES.values() for colour in palette.values()
}))

TAGLINE_SOURCE_DEFAULT = "default"
TAGLINE_SOURCE_AI = "ai"
TAGLINE_SOURCE_CUSTOM = "custom"

CONFIG_KEYS = (
    "title", "colour_bg", "colour_text", "background", "font", "icon", "layout", "cta",
)
# Optional key: a stored config without it is still valid and means "none".
OPTIONAL_CONFIG_KEYS = ("animation",)
ANIMATIONS = ("none", "blink", "pulse", "slide")
DEFAULT_ANIMATION = "none"
ALL_CONFIG_KEYS = CONFIG_KEYS + OPTIONAL_CONFIG_KEYS
ICON_OPTIONS = tuple(customisation.OPTIONS["decorations"]) + ("none",)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


class RandomSource(Protocol):
    def random(self) -> float: ...  # [0.0, 1.0)

    def choices(self, population, weights): ...  # weighted pick, one result


@dataclass(frozen=True)
class BannerSelection:
    kind: str  # "house" or "participant"
    website: Optional[object] = None


HOUSE = "house"
PARTICIPANT = "participant"


def _plain_text(value, max_length, min_length):
    """Return (normalised, error) for whitespace-normalised plain text."""
    if not isinstance(value, str):
        return "", "Must be text."
    text = " ".join(value.split())
    if _CONTROL_CHARS_RE.search(text):
        return text, "Contains control characters."
    if len(text) < min_length:
        return text, "Too short."
    if len(text) > max_length:
        return text, f"Limited to {max_length} characters."
    return text, None


def validate_tagline(text):
    """Return ``(normalised_text, error)``. The empty string is valid."""
    return _plain_text(text, BANNER_TAGLINE_MAX, 0)


def validate_config(data):
    """Validate a Banner_Config. Returns ``(clean, errors)``.

    Unknown keys, missing keys and unsupported values are errors. When
    ``errors`` is non-empty the caller must persist nothing.
    """
    if not isinstance(data, dict):
        return {}, {"banner_config": "Banner settings must be an object."}

    errors = {}
    clean = {}

    for key in data:
        if key not in ALL_CONFIG_KEYS:
            errors[str(key)[:40]] = "Unknown option."

    for key in CONFIG_KEYS:
        if key not in data:
            errors[key] = "Required."
            continue
        value = data[key]
        if key == "title":
            text, error = _plain_text(value, BANNER_TITLE_MAX, 1)
            if error:
                errors[key] = error
            else:
                clean[key] = text
            continue
        if key in ("colour_bg", "colour_text"):
            allowed = BANNER_SWATCHES
        elif key == "background":
            allowed = customisation.OPTIONS["background"]
        elif key == "font":
            allowed = customisation.OPTIONS["font"]
        elif key == "icon":
            allowed = ICON_OPTIONS
        elif key == "layout":
            allowed = LAYOUTS
        else:
            allowed = CTA_OPTIONS
        if not isinstance(value, str) or value not in allowed:
            errors[key] = "Unsupported choice."
        else:
            clean[key] = value

    # Optional keys: absent is fine (treated as "none"); present must be valid.
    if "animation" in data:
        value = data["animation"]
        if not isinstance(value, str) or value not in ANIMATIONS:
            errors["animation"] = "Unsupported choice."
        else:
            clean["animation"] = value

    return clean, errors


def save_tagline(website, submitted):
    """Apply the tagline save rules (Req 3.7-3.9). Raises ValueError if invalid."""
    text, error = validate_tagline(submitted)
    if error:
        raise ValueError(error)
    if text == DEFAULT_TAGLINE:
        website.tagline_source = TAGLINE_SOURCE_DEFAULT
        website.stored_tagline = ""
    elif text == (website.stored_tagline or ""):
        return
    else:
        website.stored_tagline = text
        website.tagline_source = TAGLINE_SOURCE_CUSTOM


def reset_tagline(website):
    website.tagline_source = TAGLINE_SOURCE_DEFAULT
    website.stored_tagline = ""


def derive_defaults(website):
    """Banner_Config derived from the Homestead (no tagline)."""
    custom = (
        getattr(website, "published_customisation", None)
        if getattr(website, "is_published", False) else None
    ) or getattr(website, "customisation", None) or {}
    if not isinstance(custom, dict):
        custom = {}
    defaults = customisation.default_customisation()
    colours = custom.get("colours")
    if not isinstance(colours, dict):
        colours = {}
    colours = {**defaults["colours"], **colours}
    background = custom.get("background")
    font = custom.get("font")
    title = (
        getattr(website, "published_title", None) if getattr(website, "is_published", False)
        else None
    ) or getattr(website, "title", "") or ""
    title = " ".join(title.split())[:BANNER_TITLE_MAX] or "Untitled Homestead"
    return {
        "title": title,
        "colour_bg": colours.get("background", defaults["colours"]["background"]),
        "colour_text": colours.get("text", defaults["colours"]["text"]),
        "background": background if background in customisation.OPTIONS["background"]
        else defaults["background"],
        "font": font if font in customisation.OPTIONS["font"] else defaults["font"],
        "icon": "none",
        "layout": "classic",
        "cta": DEFAULT_CTA,
        "animation": DEFAULT_ANIMATION,
    }


def effective_config(website):
    """Return ``(config, tagline)`` to render for ``website``."""
    saved = getattr(website, "banner_config", None)
    config = None
    if saved is not None:
        clean, errors = validate_config(saved)
        if not errors:
            config = clean
    if config is None:
        config = derive_defaults(website)
    tagline = getattr(website, "stored_tagline", "") or DEFAULT_TAGLINE
    return config, tagline


def apply_tagline(website, tagline):
    """Store an AI tagline override. Never touches ``banner_config``.

    Returns True when stored, False for a no-op.
    """
    if website.tagline_source == TAGLINE_SOURCE_CUSTOM:
        return False
    text, error = validate_tagline(tagline)
    if error or not text:
        return False
    website.stored_tagline = text
    website.tagline_source = TAGLINE_SOURCE_AI
    return True


def select_banner(host, candidates, random_source=random, viewer_site=None,
                  neighbour_ids=()):
    """Choose the banner for ``host``: the House_Banner or one Participant.

    ``viewer_site`` (the logged-in viewer's Homestead) is never advertised
    (Req 9.2). Candidates whose id is in ``neighbour_ids`` (accepted Neighbours
    of the host) stay eligible but have their weight scaled by
    ``NEIGHBOUR_WEIGHT_FACTOR`` (Req 9.1).
    """
    if random_source.random() < HOUSE_BANNER_CHANCE:
        return BannerSelection(HOUSE)

    viewer_id = getattr(viewer_site, "id", None)
    eligible = [
        c for c in candidates
        if c.id != host.id and c.id != viewer_id
        and c.is_published and c.bannerswap_enabled
    ]
    scored = recommendations.score_candidates(
        host.id, host.tags, host.category, eligible, limit=len(eligible) or 1
    )
    positive = [r for r in scored if r.score > 0]
    if not positive:
        return BannerSelection(HOUSE)

    known = set(neighbour_ids)
    weights = [
        r.score * NEIGHBOUR_WEIGHT_FACTOR if r.website.id in known else r.score
        for r in positive
    ]
    picked = random_source.choices([r.website for r in positive], weights)
    return BannerSelection(PARTICIPANT, picked[0])
