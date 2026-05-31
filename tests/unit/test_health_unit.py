"""Lightweight unit-style check for health logic — extend with pure functions from Stage 1."""

from mentorship_lab.main import health


def test_health_returns_ok() -> None:
    body = health()
    assert body["status"] == "ok"
