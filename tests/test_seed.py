"""Tests for scripts/seed.py and scripts/reset_demo.py."""
import pytest
from werkzeug.security import check_password_hash

from app import create_app
from app.extensions import db
from app.models import (
    FRIENDSHIP_ACCEPTED,
    FRIENDSHIP_PENDING,
    Activity,
    Friendship,
    User,
    Website,
)
from app.neighbourhoods import NEIGHBOURHOOD_KEYS
from app.services import webrings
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


def test_seed_builds_rings_of_four_and_three(seeded):
    app, _ = seeded
    with app.app_context():
        graph = webrings.load_graph()
        ids = {s.owner.username: s.id for s in Website.query.all()}
        ring_a = webrings.ring_for(ids["turbo_tony"], graph)
        ring_b = webrings.ring_for(ids["rom_hoarder"], graph)
        assert webrings.member_count(ring_a) == 4
        assert webrings.member_count(ring_b) == 3
        assert set(ring_a).isdisjoint(ring_b)
        # Pending requests never join a ring.
        assert ids["thrash_terry"] not in ring_a
        assert not webrings.has_ring(webrings.ring_for(ids["thrash_terry"], graph))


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


def test_reset_refuses_in_production(tmp_path):
    flask_app = _app_for(f"sqlite:///{tmp_path / 'cyberstead-demo.db'}", APP_ENV="production", DEMO_MODE=True)
    with pytest.raises(DemoResetRefused):
        check_safe(flask_app)


def test_reset_works_on_demo_marked_database(tmp_path):
    # The demo rule requires instance/cyberstead-demo.db or DEMO_MODE=1; use DEMO_MODE
    # with a demo-named temp file so the real instance directory is never touched.
    flask_app = _app_for(f"sqlite:///{tmp_path / 'cyberstead-demo.db'}", DEMO_MODE=True)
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
