"""Property 12: the 20% draw picks the House_Banner below its threshold.

**Validates: Requirements 5.2**
"""
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services import bannerswap

SETTINGS = settings(max_examples=100, deadline=None)

THRESHOLD = bannerswap.HOUSE_BANNER_CHANCE
TAGS = ["cars", "cats", "ufos", "metal", "retro gaming"]


class StubRandom:
    """Stub Random_Source: fixed draw, records calls, picks the first choice."""

    def __init__(self, draw):
        self.draw = draw
        self.random_calls = 0
        self.choices_calls = []

    def random(self):
        self.random_calls += 1
        return self.draw

    def choices(self, population, weights):
        self.choices_calls.append((list(population), list(weights)))
        return [population[0]]


def _site(site_id, tags, category="QuarterMile", published=True, enabled=True):
    return SimpleNamespace(
        id=site_id, tags=list(tags), category=category,
        is_published=published, bannerswap_enabled=enabled, published_at=None,
    )


tag_lists = st.lists(st.sampled_from(TAGS), max_size=4)
categories = st.sampled_from(["QuarterMile", "MoshPit", "DustyAttic", "ObscurityDept"])


@st.composite
def hosts_and_candidates(draw):
    host = _site(0, draw(tag_lists), draw(categories))
    specs = draw(st.lists(
        st.tuples(tag_lists, categories, st.booleans(), st.booleans()), max_size=6
    ))
    candidates = [
        _site(i + 1, tags, cat, published, enabled)
        for i, (tags, cat, published, enabled) in enumerate(specs)
    ]
    return host, candidates


below = st.floats(min_value=0.0, max_value=THRESHOLD, exclude_max=True)
at_or_above = st.floats(min_value=THRESHOLD, max_value=1.0, exclude_max=True)


@SETTINGS
@given(hosts_and_candidates(), below)
def test_draw_below_threshold_returns_house_banner(data, draw):
    host, candidates = data
    rng = StubRandom(draw)

    selection = bannerswap.select_banner(host, candidates, rng)

    assert selection.kind == bannerswap.HOUSE
    assert selection.website is None
    assert rng.random_calls == 1
    assert rng.choices_calls == []  # candidates were never ranked or picked


@SETTINGS
@given(at_or_above)
def test_draw_at_or_above_threshold_proceeds_to_ranking(draw):
    # A guaranteed eligible candidate sharing a tag with the host.
    host = _site(0, ["cars"])
    candidate = _site(1, ["cars"], category="MoshPit")
    rng = StubRandom(draw)

    selection = bannerswap.select_banner(host, [candidate], rng)

    assert selection.kind == bannerswap.PARTICIPANT
    assert selection.website is candidate
    assert len(rng.choices_calls) == 1


def test_boundary_draws():
    host = _site(0, ["cars"])
    candidate = _site(1, ["cars"])

    just_below = StubRandom(0.1999999)
    assert bannerswap.select_banner(host, [candidate], just_below).kind == bannerswap.HOUSE

    at_threshold = StubRandom(THRESHOLD)
    selection = bannerswap.select_banner(host, [candidate], at_threshold)
    assert selection.kind == bannerswap.PARTICIPANT
