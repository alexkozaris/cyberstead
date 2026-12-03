"""Property 15: select_banner always honours the eligibility invariant.

Feature: banner-swap, Property 15: Selection always honours the eligibility invariant

**Validates: Requirements 1.4, 1.5, 5.1, 5.3, 5.6, 5.12**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap

TAGS = ["cars", "turbo", "space", "cats", "metal", "gaming", "Cars ", "SPACE"]
CATEGORIES = ["QuarterMile", "MoshPit", "DustyAttic", None]


class StubRandom:
    """Deterministic Random_Source driven by hypothesis-generated numbers."""

    def __init__(self, draw, pick):
        self._draw = draw
        self._pick = pick

    def random(self):
        return self._draw

    def choices(self, population, weights):
        assert len(population) == len(weights) > 0
        return [population[self._pick % len(population)]]


sites = st.builds(
    lambda tags, category, published, enabled: SimpleNamespace(
        tags=tags,
        category=category,
        is_published=published,
        bannerswap_enabled=enabled,
        published_at=None,
    ),
    st.lists(st.sampled_from(TAGS), max_size=5),
    st.sampled_from(CATEGORIES),
    st.booleans(),
    st.booleans(),
)


@st.composite
def scenarios(draw):
    host = draw(sites)
    others = draw(st.lists(sites, max_size=12))
    everyone = [host] + others
    for i, site in enumerate(everyone, start=1):
        site.id = i
    candidates = list(others)
    # The host may appear in the candidate list; it must still never be chosen.
    if draw(st.booleans()):
        candidates.insert(draw(st.integers(0, len(candidates))), host)
    draw_value = draw(st.floats(min_value=0.0, max_value=1.0, exclude_max=True))
    pick = draw(st.integers(min_value=0, max_value=50))
    return host, candidates, StubRandom(draw_value, pick)


@settings(max_examples=200, deadline=None)
@given(scenarios())
def test_selection_honours_eligibility_invariant(scenario):
    host, candidates, rng = scenario

    selection = bannerswap.select_banner(host, candidates, rng)

    if selection.kind == bannerswap.HOUSE:
        assert selection.website is None
        return

    assert selection.kind == bannerswap.PARTICIPANT
    chosen = selection.website
    assert chosen is not host
    assert chosen.id != host.id
    assert chosen.is_published is True
    assert chosen.bannerswap_enabled is True
    assert any(chosen is c for c in candidates)
