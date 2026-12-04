"""Tests for the optional --with-webring-input seed dataset."""
from pathlib import Path

import pytest

from app import create_app
from app.models import Friendship, User, Webring, WebringMembership, Website
from app.neighbourhoods import NEIGHBOURHOOD_KEYS
from config import TestConfig
from scripts import demo_data, reset_demo
from scripts.reset_demo import DemoResetRefused, reset
from scripts.seed import seed

CLUSTERS = [
    ("weld_wizard_wes", "casemod_carla", "valve_vera"),
    ("lens_and_rust_lou", "gasworks_gordon", "derelict_dee"),
    ("cabinet_cass", "solder_sam", "midnight_mabel"),
]


def _forbid_bedrock():
    raise AssertionError("Bedrock must not be called while seeding")


def test_default_seed_has_no_extra_sites(app):
    app.config["BEDROCK_CLIENT_FACTORY"] = _forbid_bedrock
    counts = seed(app)
    extra = {e["username"] for e in demo_data.EXTRA_HOMESTEADS}
    with app.app_context():
        assert counts["websites"] == len(demo_data.HOMESTEADS) == 12
        assert Website.query.count() == 12
        assert not extra & {u.username for u in User.query.all()}


def test_option_seeds_extra_sites_outside_rings_and_friendships(app):
    app.config["BEDROCK_CLIENT_FACTORY"] = _forbid_bedrock
    counts = seed(app, with_webring_input=True)
    extra = {e["username"] for e in demo_data.EXTRA_HOMESTEADS}
    assert len(extra) == 9
    assert counts["websites"] == counts["users"] == 21
    with app.app_context():
        sites = {s.owner.username: s for s in Website.query.all()}
        assert len(sites) == 21 and User.query.count() == 21
        assert all(s.is_published for s in sites.values())
        for cluster in CLUSTERS:
            categories = {sites[name].category for name in cluster}
            assert len(categories) == 3 and categories <= set(NEIGHBOURHOOD_KEYS)
        extra_ids = {sites[name].id for name in extra}
        assert not {m.website_id for m in WebringMembership.query.all()} & extra_ids
        for f in Friendship.query.all():
            assert not {f.requester_id, f.addressee_id} & extra_ids
        assert Webring.query.count() == counts["webrings"]
    assert counts["accepted"] == len(demo_data.ACCEPTED_FRIENDSHIPS)
    assert counts["webrings"] == 6


def test_reset_forwards_option_and_still_refuses_non_demo(app, tmp_path, monkeypatch):
    seen = {}

    def fake_seed(flask_app, with_webring_input=False):
        seen["flag"] = with_webring_input
        return {}

    monkeypatch.setattr(reset_demo, "seed", fake_seed)
    monkeypatch.setattr(reset_demo, "INSTANCE_DIR", tmp_path)
    flask_app = create_app(type("_C", (TestConfig,), {
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'cyberstead-demo.db'}"}))
    reset(flask_app, with_webring_input=True)
    assert seen["flag"] is True
    reset(flask_app)
    assert seen["flag"] is False
    seen.clear()
    with pytest.raises(DemoResetRefused):
        reset(app, with_webring_input=True)  # `app` is not the demo database
    assert seen == {}


def test_reset_cli_flag_is_parsed(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(reset_demo, "reset", lambda app, with_webring_input=False: calls.append(with_webring_input) or {})
    assert reset_demo.main(["--yes", "--with-webring-input"]) == 0
    assert reset_demo.main(["--yes"]) == 0
    assert calls == [True, False]


def test_steering_command_runs_reset_with_option():
    text = (Path(__file__).resolve().parent.parent / ".kiro/steering/seed-webring-input.md").read_text()
    assert "inclusion: manual" in text
    assert (
        "DATABASE_URL=sqlite:///cyberstead-demo.db .venv/bin/python scripts/reset_demo.py --yes --with-webring-input"
    ) in text
