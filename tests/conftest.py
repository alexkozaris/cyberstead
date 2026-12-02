"""Shared pytest fixtures.

Models and services are imported lazily inside fixtures so that this module
can be collected before they exist. Tests never call live Bedrock: use
``StubBedrock`` (via the ``stub_bedrock`` fixture) in place of a boto3 client.
"""
import json

import pytest


class StubBedrock:
    """Stand-in for a boto3 ``bedrock-runtime`` client.

    ``response`` may be:
      * a dict shaped like a Converse API response (returned as is),
      * a dict/list (JSON-encoded into a Converse-style text response),
      * a str (used as the model's raw text output),
      * a callable taking the ``converse`` kwargs and returning any of the above.
    ``exception`` (instance or class) is raised by ``converse`` when set.
    Every call's keyword arguments are appended to ``calls``.
    """

    DEFAULT_RESPONSE = {
        "category": "ObscurityDept",
        "tags": ["test tag"],
        "summary": "Updated the Homestead.",
    }

    def __init__(self, response=None, exception=None):
        self.response = self.DEFAULT_RESPONSE if response is None else response
        self.exception = exception
        self.calls = []

    @property
    def call_count(self):
        return len(self.calls)

    @staticmethod
    def converse_response(text):
        return {
            "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
        }

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        if self.exception is not None:
            raise self.exception
        response = self.response
        if callable(response):
            response = response(**kwargs)
        if isinstance(response, dict) and "output" in response:
            return response
        if isinstance(response, str):
            return self.converse_response(response)
        return self.converse_response(json.dumps(response))


@pytest.fixture
def app(tmp_path):
    """Application bound to a throwaway SQLite file, with tables created."""
    from app import create_app
    from app.extensions import db
    from config import TestConfig

    class _IsolatedConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"

    flask_app = create_app(_IsolatedConfig)
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def stub_bedrock():
    """A StubBedrock returning a valid default response. Reconfigure per test."""
    return StubBedrock()
