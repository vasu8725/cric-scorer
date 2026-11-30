"""Shared pytest fixtures for CricScorer."""
import pytest
from src.models import Player


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    """Give every test a known HMAC key and a clean session registry."""
    monkeypatch.setenv("MOBILE_HASH_KEY", "test-secret-key")
    Player._mobiles_in_session.clear()
    yield
    Player._mobiles_in_session.clear()
