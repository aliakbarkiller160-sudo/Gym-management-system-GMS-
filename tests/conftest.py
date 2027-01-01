import re
import sys
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import models.admin  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repository import JsonFileRepository  # noqa: E402

# Real hashing cost is ~1s per call; stored hashes carry their own count, so checks still work.
models.admin._ITERATIONS = 1_000


class FakeClock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FakeClock(datetime(2027, 1, 15, 9, 0))


@pytest.fixture
def data_file(tmp_path):
    return tmp_path / "gym.json"


@pytest.fixture
def app(data_file, clock):
    return create_app(repo=JsonFileRepository(data_file), clock=clock, secret_key="test-secret")


@pytest.fixture
def service(app):
    return app.state.service


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def api(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert response.status_code == 200
    return client


def csrf_from(html):
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "csrf token missing from page"
    return match.group(1)


@pytest.fixture
def web(client):
    token = csrf_from(client.get("/login").text)
    response = client.post(
        "/login", data={"username": "admin", "password": "admin123", "next": "/", "csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    client.csrf = csrf_from(client.get("/").text)
    return client
