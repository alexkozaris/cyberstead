"""Tests for scripts/seed.py and scripts/reset_demo.py."""
import pytest
from werkzeug.security import check_password_hash

from app import create_app
from app.extensions import db
from app.models import (
    FRIENDSHIP_ACCEPTED,
    FRIENDSHIP_PENDING,
    Activity,
    MEMBERSHIP_ACCEPTED,
    MEMBERSHIP_DECLINED,
    MEMBERSHIP_INVITED,
    MEMBERSHIP_LEFT,
    WEBRING_AI,
    WEBRING_MANUAL,
    Friendship,
    User,
    Webring,
    WebringMembership,
    WebringPost,
    Website,
)
from app.neighbourhoods import NEIGHBOURHOOD_KEYS
from app.services import bannerswap, webrings
from config import INSTANCE_DIR, TestConfig
from scripts import demo_data, reset_demo
from scripts.reset_demo import DemoResetRefused, check_safe, is_demo_database, reset
from scripts.seed import SeedError, seed


def _forbid_bedrock():
    raise AssertionError("Bedrock must not be called while seeding")


@pytest.fixture
def seeded(app):
    app.config["BEDROCK_CLIENT_FACTORY"] = _forbid_bedrock
    counts = seed(app)
    return app, counts


def test_seed_counts(seeded):
    app, counts = seeded
    expected_activities = sum(len(h["updates"]) for h in demo_data.HOMESTEADS)
    assert counts == {
        "users": len(demo_data.HOMESTEADS),
        "websites": len(demo_data.HOMESTEADS),
        "activities": expected_activities,
        "accepted": len(demo_data.ACCEPTED_FRIENDSHIPS),
        "pending": len(demo_data.PENDING_REQUESTS),
        "webrings": len(demo_data.CONVERTED_RING_NAMES) + len(demo_data.WEBRINGS),
        "board_posts": len(demo_data.BOARD_POSTS),
    }
    with app.app_context():
        assert User.query.count() == counts["users"]
        assert Website.query.count() == counts["websites"]
        assert Activity.query.count() == expected_activities
        assert Friendship.query.filter_by(status=FRIENDSHIP_ACCEPTED).count() == counts["accepted"]
        assert Friendship.query.filter_by(status=FRIENDSHIP_PENDING).count() == counts["pending"]


def test_seed_websites_published_and_cover_all_neighbourhoods(seeded):
    app, _ = seeded
    with app.app_context():
        sites = Website.query.all()
        assert all(s.is_published for s in sites)
        assert {s.category for s in sites} == set(NEIGHBOURHOOD_KEYS)
        assert len(NEIGHBOURHOOD_KEYS) == 9


def test_seed_passwords_hashed_and_demo_login_works(seeded):
    app, _ = seeded
    with app.app_context():
        for user in User.query.all():
            assert user.password_hash != demo_data.DEMO_PASSWORD
            assert check_password_hash(user.password_hash, demo_data.DEMO_PASSWORD)
    username = demo_data.HOMESTEADS[0]["username"]
    response = app.test_client().post(
        "/login",
        data={"username": username, "password": demo_data.DEMO_PASSWORD},
    )
    assert response.status_code == 302
    assert "/login" not in response.headers["Location"]


def test_seed_converts_friendship_rings(seeded):
    app, _ = seeded
    with app.app_context():
        ids = {s.owner.username: s.id for s in Website.query.all()}
        by_name = {r.name: r for r in Webring.query.all()}
        ring_a = by_name[demo_data.CONVERTED_RING_NAMES[0]]
        ring_b = by_name[demo_data.CONVERTED_RING_NAMES[1]]
        assert ring_a.origin == ring_b.origin == WEBRING_MANUAL
        assert len(webrings.active_member_ids(ring_a.id)) == 4
        assert len(webrings.active_member_ids(ring_b.id)) == 3
        # Pending friendship requests never join a ring.
        assert ids["thrash_terry"] not in webrings.active_member_ids(ring_a.id)
        assert ids["toastmaster_ted"] not in webrings.active_member_ids(ring_b.id)


def test_seed_webring_coverage(seeded):
    app, _ = seeded
    with app.app_context():
        rings = Webring.query.all()
        assert sum(r.origin == WEBRING_MANUAL for r in rings) >= 3
        assert sum(r.origin == WEBRING_AI for r in rings) >= 3
        categories = {s.id: s.category for s in Website.query.all()}
        spanning = [
            r for r in rings
            if len({categories[i] for i in webrings.active_member_ids(r.id)}) >= 3
        ]
        assert spanning
        analog = Webring.query.filter_by(name="The Analog Afterlife").one()
        assert analog.origin == WEBRING_AI and analog in spanning
        counts = {}
        for m in WebringMembership.query.filter_by(status=MEMBERSHIP_ACCEPTED):
            counts[m.website_id] = counts.get(m.website_id, 0) + 1
        assert any(n > 1 for n in counts.values())
        invited = WebringMembership.query.filter_by(status=MEMBERSHIP_INVITED).all()
        assert len(invited) >= 3
        assert all(m.explanation and m.webring.origin == WEBRING_AI for m in invited)
        assert WebringMembership.query.filter_by(status=MEMBERSHIP_DECLINED).count() >= 1
        assert WebringMembership.query.filter_by(status=MEMBERSHIP_LEFT).count() >= 1
        assert any(m.website.owner.username == "garage_gail" for m in invited)


def test_seed_board_posts_come_from_accepted_members(seeded):
    app, _ = seeded
    with app.app_context():
        posts = WebringPost.query.all()
        assert len({p.webring_id for p in posts}) >= 2
        for post in posts:
            assert webrings.is_accepted_member(post.webring_id, post.website_id)


def test_seed_fails_clearly_for_unknown_username(app, monkeypatch):
    monkeypatch.setattr(demo_data, "BOARD_POSTS", [("The Analog Afterlife", "nobody", "Hello there", 1)])
    with pytest.raises(SeedError, match="nobody"):
        seed(app)


def test_seed_rejects_post_by_non_accepted_member(app, monkeypatch):
    monkeypatch.setattr(
        demo_data, "BOARD_POSTS", [("The Analog Afterlife", "garage_gail", "Hello there", 1)])
    with pytest.raises(SeedError, match="not an accepted member"):
        seed(app)


def test_seed_twice_raises(seeded):
    app, counts = seeded
    with pytest.raises(SeedError):
        seed(app)
    with app.app_context():
        assert User.query.count() == counts["users"]


def test_is_demo_database_accepts_demo_file_and_uri():
    demo_path = INSTANCE_DIR / reset_demo.DEMO_DB_FILENAME
    assert is_demo_database(str(demo_path))
    assert is_demo_database(f"sqlite:///{demo_path}")
    assert is_demo_database(f"sqlite:///{reset_demo.DEMO_DB_FILENAME}")


@pytest.mark.parametrize(
    "target",
    [
        str(INSTANCE_DIR / "cyberstead.db"),
        "sqlite:///cyberstead.db",
        "sqlite:///:memory:",
        "sqlite://",
        "postgresql://user@host/cyberstead-demo.db",
        "/tmp/cyberstead-demo.db",
    ],
)
def test_is_demo_database_rejects_others(target):
    assert not is_demo_database(target)


def _app_for(uri, **overrides):
    attrs = {"SQLALCHEMY_DATABASE_URI": uri, **overrides}
    config = type("_ResetConfig", (TestConfig,), attrs)
    return create_app(config)


def test_reset_refuses_non_demo_database_without_destroying_data(app):
    seed(app)  # `app` uses tmp_path/test.db, not the demo database
    with pytest.raises(DemoResetRefused):
        check_safe(app)
    with pytest.raises(DemoResetRefused):
        reset(app)
    with app.app_context():
        assert User.query.count() == len(demo_data.HOMESTEADS)


def test_reset_refuses_in_production(tmp_path, monkeypatch):
    monkeypatch.setattr(reset_demo, "INSTANCE_DIR", tmp_path)
    flask_app = _app_for(f"sqlite:///{tmp_path / 'cyberstead-demo.db'}", APP_ENV="production")
    with pytest.raises(DemoResetRefused):
        check_safe(flask_app)


def test_reset_ignores_demo_mode_setting(app):
    app.config["DEMO_MODE"] = True
    with pytest.raises(DemoResetRefused):
        check_safe(app)


def test_reset_works_on_demo_marked_database(tmp_path, monkeypatch):
    # The demo rule requires instance/cyberstead-demo.db. Point the instance directory at
    # tmp_path so the real instance directory is never touched.
    monkeypatch.setattr(reset_demo, "INSTANCE_DIR", tmp_path)
    flask_app = _app_for(f"sqlite:///{tmp_path / 'cyberstead-demo.db'}")
    with flask_app.app_context():
        db.create_all()
        db.session.add(User(username="leftover", password_hash="x"))
        db.session.commit()
    try:
        counts = reset(flask_app)
        assert counts["users"] == len(demo_data.HOMESTEADS)
        with flask_app.app_context():
            assert User.query.filter_by(username="leftover").first() is None
            assert User.query.count() == len(demo_data.HOMESTEADS)
        # Resetting again is repeatable.
        assert reset(flask_app)["users"] == len(demo_data.HOMESTEADS)
    finally:
        with flask_app.app_context():
            db.session.remove()
            db.engine.dispose()


# --------------------------------------------------------------- BannerSwap seed data


class _NeverHouseRandom:
    """Random_Source that never draws the House_Banner and picks the first choice."""

    def random(self):
        return 0.99

    def choices(self, population, weights):
        return [population[0]]


def _participants():
    return Website.query.filter_by(bannerswap_enabled=True, is_published=True).all()


def test_seed_has_participants_and_non_participants(seeded):
    app, _ = seeded
    with app.app_context():
        participants = _participants()
        assert participants
        assert Website.query.filter_by(bannerswap_enabled=False).count() > 0
        assert len({s.category for s in participants}) >= 2


def test_seed_participants_include_customised_and_derived_banners(seeded):
    app, _ = seeded
    with app.app_context():
        participants = _participants()
        assert any(s.banner_config is not None for s in participants)
        derived = [s for s in participants if s.banner_config is None]
        assert derived
        for site in derived:
            assert bannerswap.effective_config(site)[0] == bannerswap.derive_defaults(site)


def test_seeded_banner_data_passes_validation(seeded):
    app, _ = seeded
    with app.app_context():
        for site in Website.query.all():
            if site.banner_config is not None:
                clean, errors = bannerswap.validate_config(site.banner_config)
                assert not errors
                assert clean == site.banner_config
            text, error = bannerswap.validate_tagline(site.stored_tagline)
            assert error is None
            assert text == site.stored_tagline
            assert site.tagline_source in (
                bannerswap.TAGLINE_SOURCE_DEFAULT,
                bannerswap.TAGLINE_SOURCE_AI,
                bannerswap.TAGLINE_SOURCE_CUSTOM,
            )


def test_seed_has_host_with_cross_neighbourhood_shared_tag_candidate(seeded):
    app, _ = seeded
    with app.app_context():
        participants = _participants()
        pairs = [
            (host, other)
            for host in participants
            for other in participants
            if host.id != other.id
            and host.category != other.category
            and set(host.tags) & set(other.tags)
        ]
        assert pairs
        host, _other = pairs[0]
        selection = bannerswap.select_banner(host, participants, _NeverHouseRandom())
        assert selection.kind == bannerswap.PARTICIPANT
        assert selection.website.id != host.id


def test_seed_makes_no_bedrock_call(app):
    calls = []

    def factory():
        calls.append(1)
        raise AssertionError("Bedrock must not be called while seeding")

    app.config["BEDROCK_CLIENT_FACTORY"] = factory
    seed(app)
    assert calls == []


def test_reseed_is_repeatable_for_bannerswap_data(tmp_path, monkeypatch):
    monkeypatch.setattr(reset_demo, "INSTANCE_DIR", tmp_path)
    flask_app = _app_for(f"sqlite:///{tmp_path / 'cyberstead-demo.db'}")
    flask_app.config["BEDROCK_CLIENT_FACTORY"] = _forbid_bedrock

    def snapshot():
        with flask_app.app_context():
            return sorted(
                (
                    s.owner.username,
                    s.bannerswap_enabled,
                    s.bannerswap_auto_tagline,
                    s.banner_config,
                    s.stored_tagline,
                    s.tagline_source,
                )
                for s in Website.query.all()
            )

    try:
        with flask_app.app_context():
            db.create_all()
        first = reset(flask_app)
        before = snapshot()
        second = reset(flask_app)
        assert first == second
        assert snapshot() == before
    finally:
        with flask_app.app_context():
            db.session.remove()
            db.engine.dispose()
