"""Property 14: no positive-score candidate forces the House_Banner.
**Validates: Requirements 5.7**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap

SETTINGS = settings(max_examples=100, deadline=None)

TAG_POOL = ["cars", "cats", "ufos", "metal", "retro gaming", "aquariums", "telescopes", "recipes"]
CATEGORIES = ["QuarterMile", "SiliconSwamp", "DustyAttic", "MoshPit", "ObscurityDept"]


class StubRandom:
    """Deterministic Random_Source that fails if a weighted pick is attempted."""

    def __init__(self, draw):
        self._draw = draw
        self.choices_calls = 0

    def random(self):
        return self._draw

    def choices(self, population, weights):
        self.choices_calls += 1
        raise AssertionError("weighted pick must not run without positive scores")


def _site(site_id, tags, category, published=True, enabled=True):
    return SimpleNamespace(
        id=site_id, tags=list(tags), category=category,
        is_published=published, bannerswap_enabled=enabled, published_at=None,
    )


@st.composite
def zero_score_scenarios(draw):
    """A host and candidates where every eligible candidate scores zero."""
    host_tags = draw(st.lists(st.sampled_from(TAG_POOL[:4]), max_size=4, unique=True))
    host_category = draw(st.sampled_from(CATEGORIES[:2]))
    host = _site(1, host_tags, host_category)

    candidates = []
    n = draw(st.integers(min_value=0, max_value=8))
    for i in range(n):
        # Disjoint tags and a different Neighbourhood give a score of zero.
        tags = draw(st.lists(st.sampled_from(TAG_POOL[4:]), max_size=4, unique=True))
        category = draw(st.sampled_from(CATEGORIES[2:]))
        candidates.append(_site(10 + i, tags, category))

    # Ineligible sites, even ones that would score, must not rescue the pick.
    extras = draw(st.integers(min_value=0, max_value=3))
    for j in range(extras):
        kind = draw(st.sampled_from(["unpublished", "opted-out", "host-copy"]))
        if kind == "host-copy":
            candidates.append(_site(1, host_tags, host_category))
        else:
            candidates.append(_site(
                100 + j, host_tags or ["cars"], host_category,
                published=kind != "unpublished", enabled=kind != "opted-out",
            ))
    return host, candidates


draws = st.floats(min_value=bannerswap.HOUSE_BANNER_CHANCE, max_value=1.0,
                  exclude_max=True, allow_nan=False)


@SETTINGS
@given(zero_score_scenarios(), draws)
def test_zero_score_candidates_force_house_banner(scenario, draw):
    host, candidates = scenario
    rng = StubRandom(draw)

    selection = bannerswap.select_banner(host, candidates, rng)

    assert selection.kind == bannerswap.HOUSE
    assert selection.website is None
    assert rng.choices_calls == 0


@SETTINGS
@given(st.lists(st.sampled_from(CATEGORIES), max_size=5), draws)
def test_host_without_tags_or_category_gets_house_banner(categories, draw):
    host = _site(1, [], None)
    candidates = [_site(10 + i, ["cars"], c) for i, c in enumerate(categories)]

    selection = bannerswap.select_banner(host, candidates, StubRandom(draw))

    assert selection.kind == bannerswap.HOUSE


def test_empty_candidate_list_gives_house_banner_at_threshold():
    host = _site(1, ["cars"], "QuarterMile")
    selection = bannerswap.select_banner(
        host, [], StubRandom(bannerswap.HOUSE_BANNER_CHANCE)
    )
    assert selection.kind == bannerswap.HOUSE
