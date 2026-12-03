"""Unit tests for app/services/bannerswap.py.

Requirements 2.8, 2.12, 3.7-3.10, 5.8.
"""
from types import SimpleNamespace

import pytest

from app.extensions import db
from app.models import FRIENDSHIP_ACCEPTED, Friendship, User, Website
from app.services import bannerswap, customisation


def _site(**overrides):
    values = dict(
        id=1,
        is_published=True,
        title="Tony's Turbo Garage",
        published_title="Tony's Turbo Garage",
        customisation={
            "colours": {"background": "#001122", "text": "#ffee00"},
            "background": "starfield",
            "font": "Impact",
        },
        published_customisation=None,
        banner_config=None,
        stored_tagline="",
        tagline_source="default",
    )
    values.update(overrides)
    values["published_customisation"] = values["customisation"]
    return SimpleNamespace(**values)


# --- derive_defaults (2.8) -------------------------------------------------

def test_derive_defaults_from_known_customisation():
    assert bannerswap.derive_defaults(_site()) == {
        "title": "Tony's Turbo Garage",
        "colour_bg": "#001122",
        "colour_text": "#ffee00",
        "background": "starfield",
        "font": "Impact",
        "icon": "none",
        "layout": "classic",
        "cta": "CLICK HERE!",
        "animation": "none",
    }


def test_derive_defaults_has_no_tagline_key():
    assert "tagline" not in bannerswap.derive_defaults(_site())


def test_derive_defaults_falls_back_to_default_customisation():
    defaults = customisation.default_customisation()
    config = bannerswap.derive_defaults(_site(customisation={}))
    assert config["colour_bg"] == defaults["colours"]["background"]
    assert config["colour_text"] == defaults["colours"]["text"]
    assert config["background"] == defaults["background"]
    assert config["font"] == defaults["font"]


def test_derive_defaults_truncates_long_title():
    config = bannerswap.derive_defaults(_site(title="x" * 100, published_title="x" * 100))
    assert len(config["title"]) == bannerswap.BANNER_TITLE_MAX


# --- stored tagline with no banner_config (2.12) ---------------------------

def test_stored_tagline_with_no_banner_config_keeps_derived_look():
    site = _site(stored_tagline="Zoom zoom!", tagline_source="ai")
    config, tagline = bannerswap.effective_config(site)
    assert tagline == "Zoom zoom!"
    assert config == bannerswap.derive_defaults(site)
    assert site.banner_config is None


def test_stored_tagline_follows_customisation_changes():
    site = _site(stored_tagline="Zoom zoom!", tagline_source="custom")
    site.customisation = site.published_customisation = {
        "colours": {"background": "#abcdef", "text": "#000000"},
        "background": "brick",
        "font": "Georgia",
    }
    config, tagline = bannerswap.effective_config(site)
    assert config["colour_bg"] == "#abcdef"
    assert config["background"] == "brick"
    assert config["font"] == "Georgia"
    assert tagline == "Zoom zoom!"


# --- empty tagline renders the Default_Tagline (2.12 / 2.11) ---------------

def test_empty_stored_tagline_renders_default_tagline():
    _, tagline = bannerswap.effective_config(_site(stored_tagline=""))
    assert tagline == bannerswap.DEFAULT_TAGLINE == "No advertisers. Just neighbours."


def test_saving_empty_tagline_renders_default_tagline():
    site = _site(stored_tagline="Old line", tagline_source="custom")
    bannerswap.save_tagline(site, "   ")
    assert site.stored_tagline == ""
    _, tagline = bannerswap.effective_config(site)
    assert tagline == bannerswap.DEFAULT_TAGLINE


# --- tagline save rules (3.7-3.10) -----------------------------------------

@pytest.mark.parametrize("source", ["default", "ai", "custom"])
def test_default_phrase_resets_source_and_clears_stored(source):
    site = _site(stored_tagline="Something" if source != "default" else "", tagline_source=source)
    bannerswap.save_tagline(site, "  No advertisers.   Just neighbours. ")
    assert site.tagline_source == "default"
    assert site.stored_tagline == ""


def test_new_text_is_stored_as_custom():
    site = _site(stored_tagline="AI line", tagline_source="ai")
    bannerswap.save_tagline(site, "My own line")
    assert (site.stored_tagline, site.tagline_source) == ("My own line", "custom")


def test_unchanged_ai_text_keeps_ai_source():
    site = _site(stored_tagline="AI line", tagline_source="ai")
    bannerswap.save_tagline(site, "AI  line")
    assert (site.stored_tagline, site.tagline_source) == ("AI line", "ai")


def test_save_tagline_rejects_overlong_text():
    site = _site()
    with pytest.raises(ValueError):
        bannerswap.save_tagline(site, "x" * (bannerswap.BANNER_TAGLINE_MAX + 1))
    assert (site.stored_tagline, site.tagline_source) == ("", "default")


def test_reset_tagline_restores_default():
    site = _site(stored_tagline="Custom", tagline_source="custom")
    bannerswap.reset_tagline(site)
    assert (site.stored_tagline, site.tagline_source) == ("", "default")
    assert bannerswap.effective_config(site)[1] == bannerswap.DEFAULT_TAGLINE


# --- a Neighbour gets no bonus (5.8) ---------------------------------------

class _RecordingRandom:
    def __init__(self, draw=0.5):
        self.draw = draw
        self.population = None
        self.weights = None

    def random(self):
        return self.draw

    def choices(self, population, weights):
        self.population = list(population)
        self.weights = list(weights)
        return [population[0]]


def _make_website(n, tags, category="QuarterMile"):
    user = User(username=f"user{n}", password_hash="x")
    site = Website(
        owner=user,
        site_number=1000 + n,
        title=f"Site {n}",
        category=category,
        tags=tags,
        is_published=True,
        bannerswap_enabled=True,
    )
    db.session.add_all([user, site])
    db.session.flush()
    return site


def test_neighbour_gets_no_selection_bonus(app):
    host = _make_website(1, ["classic cars"])
    neighbour = _make_website(2, ["classic cars"])
    stranger = _make_website(3, ["classic cars"])
    low, high = sorted((host.id, neighbour.id))
    db.session.add(Friendship(
        requester_id=host.id, addressee_id=neighbour.id, low_id=low, high_id=high,
        status=FRIENDSHIP_ACCEPTED,
    ))
    db.session.commit()

    rng = _RecordingRandom()
    selection = bannerswap.select_banner(host, [neighbour, stranger], rng)

    assert selection.kind == bannerswap.PARTICIPANT
    assert sorted(w.id for w in rng.population) == sorted([neighbour.id, stranger.id])
    assert len(set(rng.weights)) == 1  # no neighbour_ids given: no Neighbour bonus


def test_neighbour_weight_is_reduced_but_positive(app):
    host = _make_website(1, ["classic cars"])
    neighbour = _make_website(2, ["classic cars"])
    stranger = _make_website(3, ["classic cars"])
    db.session.commit()

    rng = _RecordingRandom()
    bannerswap.select_banner(host, [neighbour, stranger], rng, neighbour_ids={neighbour.id})

    weights = {w.id: wt for w, wt in zip(rng.population, rng.weights)}
    assert 0 < weights[neighbour.id] < weights[stranger.id]


def test_neighbour_is_still_selectable_when_only_candidate(app):
    host = _make_website(1, ["classic cars"])
    neighbour = _make_website(2, ["classic cars"])
    db.session.commit()

    selection = bannerswap.select_banner(
        host, [neighbour], _RecordingRandom(), neighbour_ids={neighbour.id}
    )

    assert selection.kind == bannerswap.PARTICIPANT
    assert selection.website.id == neighbour.id


def test_viewer_own_homestead_is_excluded(app):
    host = _make_website(1, ["classic cars"])
    viewer = _make_website(2, ["classic cars"])
    other = _make_website(3, ["classic cars"])
    db.session.commit()

    rng = _RecordingRandom()
    selection = bannerswap.select_banner(host, [viewer, other], rng, viewer_site=viewer)

    assert [w.id for w in rng.population] == [other.id]
    assert selection.website.id == other.id


def test_viewer_only_candidate_falls_back_to_house(app):
    host = _make_website(1, ["classic cars"])
    viewer = _make_website(2, ["classic cars"])
    db.session.commit()

    selection = bannerswap.select_banner(
        host, [viewer], _RecordingRandom(), viewer_site=viewer
    )

    assert selection.kind == bannerswap.HOUSE


# --- optional animation key (Req 10.2) -------------------------------------

def test_animation_is_optional_and_validated():
    base = {k: v for k, v in bannerswap.derive_defaults(_site()).items() if k != "animation"}
    base["colour_bg"], base["colour_text"] = bannerswap.BANNER_SWATCHES[:2]
    clean, errors = bannerswap.validate_config(base)
    assert not errors and "animation" not in clean
    for value in bannerswap.ANIMATIONS:
        clean, errors = bannerswap.validate_config({**base, "animation": value})
        assert not errors and clean["animation"] == value
    _clean, errors = bannerswap.validate_config({**base, "animation": "spin"})
    assert "animation" in errors
