"""E2E-style API tests using in-process ASGI (no separate server in CI)."""

import pytest
from fastapi.testclient import TestClient

from mentorship_lab.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health_endpoint(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
