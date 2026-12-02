"""Single source of truth for Cyberstead Neighbourhoods (fixed category set).

Source: .kiro/steering/neighbourhoods.md. Taglines are display copy only and
must not be used in logic. Sample tags are guidance, not an allowlist.
"""

from collections import namedtuple

Neighbourhood = namedtuple("Neighbourhood", ["key", "tags", "tagline"])

FALLBACK = "ObscurityDept"

# Ordered as listed in the steering document.
NEIGHBOURHOODS = (
    Neighbourhood(
        "QuarterMile",
        ("cars", "motorcycles", "motorsports"),
        "Everything is better with more horsepower.",
    ),
    Neighbourhood(
        "SiliconSwamp",
        ("computers", "programming", "technology"),
        "Have you tried compiling it from source?",
    ),
    Neighbourhood(
        "DustyAttic",
        ("collectibles", "antiques", "memorabilia", "obscure items"),
        "It's not obsolete. It's vintage.",
    ),
    Neighbourhood(
        "MoshPit",
        ("music", "bands", "concerts"),
        "Your neighbours have filed a noise complaint.",
    ),
    Neighbourhood(
        "PwnagePlaza",
        ("gaming", "RPG", "FPS", "hardware"),
        "Why am I awake at 3am?",
    ),
    Neighbourhood(
        "HungryHollow",
        ("food", "restaurants", "recipes"),
        "Never browse on an empty stomach.",
    ),
    Neighbourhood(
        "CouchDistrict",
        ("TV", "movies", "entertainment", "celebrities"),
        "Gloriously lost since 1998.",
    ),
    Neighbourhood(
        "ScenicRoute",
        ("travel", "tourism"),
        "For passionate explorers.",
    ),
    Neighbourhood(
        "ObscurityDept",
        ("anything",),
        "Somewhere, somebody collects that.",
    ),
)

NEIGHBOURHOOD_KEYS = tuple(n.key for n in NEIGHBOURHOODS)
NEIGHBOURHOODS_BY_KEY = {n.key: n for n in NEIGHBOURHOODS}


def is_valid_key(value):
    """True only for an exact, case-sensitive Neighbourhood key."""
    return isinstance(value, str) and value in NEIGHBOURHOODS_BY_KEY


def normalise_key(value, fallback=FALLBACK):
    """Return the canonical key for `value`, or `fallback` if it is not valid.

    Surrounding whitespace is stripped and matching is case-insensitive, so
    " moshpit " becomes "MoshPit". Anything else returns `fallback`
    (which may be None for callers that need to detect invalid input).
    """
    if isinstance(value, str):
        wanted = value.strip().lower()
        for key in NEIGHBOURHOOD_KEYS:
            if key.lower() == wanted:
                return key
    return fallback
