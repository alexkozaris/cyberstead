"""The Ringmaster script guard."""
import pytest
from app.services import ringmaster
from conftest import StubBedrock
from rings_helpers import make_site
from scripts import ringmaster as script


@pytest.fixture
def stub(app):
    stub = StubBedrock(response={"webrings": []})
    app.config["AI_ENABLED"] = True
    app.config["BEDROCK_CLIENT_FACTORY"] = lambda: stub
    for n in range(1, 5):
        make_site(n)
    return stub


def test_refuses_a_non_demo_database(app, stub):
    with pytest.raises(script.DiscoveryRefused):
        script.discover(app)
    assert stub.call_count == 0


def test_refuses_production_even_on_the_demo_database(app, stub):
    app.config.update(APP_ENV="production", SQLALCHEMY_DATABASE_URI="sqlite:///cyberstead-demo.db")
    with pytest.raises(script.DiscoveryRefused):
        script.discover(app)
    assert stub.call_count == 0


def test_main_returns_one_on_refusal(app, stub, capsys):
    assert script.main(["discover"], app=app) == 1
    assert "not the demo database" in capsys.readouterr().err
    assert stub.call_count == 0


def test_runs_on_the_demo_database_uri(app, stub):
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///cyberstead-demo.db"
    assert script.discover(app).ok
    assert stub.call_count == 1


def test_demo_mode_setting_no_longer_bypasses_the_check(app, stub):
    app.config["DEMO_MODE"] = True
    with pytest.raises(script.DiscoveryRefused):
        script.discover(app)
    assert stub.call_count == 0


def test_main_prints_counts_on_the_demo_database(app, stub, capsys):
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///cyberstead-demo.db"
    assert script.main(["discover"], app=app) == 0
    assert stub.call_count == 1
    assert "created 0 webring" in capsys.readouterr().out


def test_convert_needs_no_demo_check_and_no_request(app, stub, capsys):
    assert script.main(["convert"], app=app) == 0
    assert "Converted 0" in capsys.readouterr().out
    assert stub.call_count == 0
