"""Property 13: selection is a weighted pick over all positive-score candidates.

**Validates: Requirements 5.4, 5.5**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap

TAG_POOL = ["cars", "turbo", "stars", "cats", "metal", "ufo", "retro", "fish"]
CATEGORIES = ["QuarterMile", "SiliconSwamp", "DustyAttic", "MoshPit"]


class StubRandom:
    """Deterministic Random_Source: fixed draw, weighted pick by index."""

    def __init__(self, draw, pick_index):
        self.draw = draw
        self.pick_index = pick_index
        self.calls = []

    def random(self):
        return self.draw

    def choices(self, population, weights):
        self.calls.append((list(population), list(weights)))
        return [population[self.pick_index % len(population)]]


def _site(site_id, tags, category):
    return SimpleNamespace(
        id=site_id, tags=tags, category=category,
        is_published=True, bannerswap_enabled=True, published_at=None,
    )


def _expected_score(host, cand):
    shared = {t.lower() for t in host.tags} & {t.lower() for t in cand.tags}
    return 3 * len(shared) + (1 if cand.category == host.category else 0)


@st.composite
def scenarios(draw):
    host_tags = draw(st.lists(st.sampled_from(TAG_POOL), max_size=4))
    host_cat = draw(st.sampled_from(CATEGORIES))
    n = draw(st.integers(min_value=0, max_value=8))
    cands = [
        _site(
            i + 2,
            draw(st.lists(st.sampled_from(TAG_POOL), max_size=4)),
            draw(st.sampled_from(CATEGORIES)),
        )
        for i in range(n)
    ]
    return _site(1, host_tags, host_cat), cands


@settings(max_examples=100, deadline=None)
@given(
    scenarios(),
    st.floats(min_value=bannerswap.HOUSE_BANNER_CHANCE, max_value=0.999999),
    st.integers(min_value=0, max_value=50),
)
def test_weighted_pick_over_all_positive_candidates(scenario, draw_value, pick_index):
    host, cands = scenario
    expected = [(c, _expected_score(host, c)) for c in cands]
    expected = [(c, s) for c, s in expected if s > 0]

    rng = StubRandom(draw_value, pick_index)
    selection = bannerswap.select_banner(host, cands, rng)

    if not expected:
        assert selection.kind == bannerswap.HOUSE
        assert rng.calls == []
        return

    # The weighted choice saw every positive-score candidate, weighted by score.
    assert len(rng.calls) == 1
    population, weights = rng.calls[0]
    assert {c.id: w for c, w in zip(population, weights)} == {
        c.id: s for c, s in expected
    }
    assert len(population) == len(expected)
    assert all(w > 0 for w in weights)

    # The result is exactly what the Random_Source selected, so any rank
    # (not only the top) is reachable, and never a zero-score candidate.
    assert selection.kind == bannerswap.PARTICIPANT
    assert selection.website is population[pick_index % len(population)]
    assert selection.website.id in {c.id for c, _ in expected}


@settings(max_examples=50, deadline=None)
@given(scenarios())
def test_every_positive_candidate_is_selectable(scenario):
    host, cands = scenario
    positive_ids = {c.id for c in cands if _expected_score(host, c) > 0}
    reached = set()
    for index in range(len(positive_ids)):
        selection = bannerswap.select_banner(host, cands, StubRandom(0.5, index))
        if selection.kind == bannerswap.PARTICIPANT:
            reached.add(selection.website.id)
    assert reached == positive_ids
