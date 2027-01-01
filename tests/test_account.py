import pytest

from app.config import load_secret_key
from app.security import LoginThrottle
from app.services import ConflictError
from tests.conftest import csrf_from


def test_change_password(service):
    admin = service.authenticate("admin", "admin123")
    service.change_password(admin.person_id, "admin123", "n3w-password", "n3w-password")
    assert service.authenticate("admin", "admin123") is None
    assert service.authenticate("admin", "n3w-password") is not None


@pytest.mark.parametrize("current, new, confirm, message", [
    ("wrong", "n3w-password", "n3w-password", "incorrect"),
    ("admin123", "n3w-password", "other-pass", "do not match"),
    ("admin123", "admin123", "admin123", "different"),
    ("admin123", "short", "short", "8 characters"),
])
def test_change_password_rejects(service, current, new, confirm, message):
    admin = service.authenticate("admin", "admin123")
    with pytest.raises(ValueError, match=message):
        service.change_password(admin.person_id, current, new, confirm)
    assert service.authenticate("admin", "admin123") is not None


def test_create_and_delete_admin(service):
    me = service.authenticate("admin", "admin123")
    other = service.create_admin("Sara Khan", "0300-5550000", "Sara", "desk-pass1")
    assert other.username == "sara"
    with pytest.raises(ConflictError):
        service.create_admin("Dup", "0300-5550001", "sara", "desk-pass1")
    with pytest.raises(ConflictError):
        service.delete_admin(me.person_id, me.person_id)
    service.delete_admin(other.person_id, me.person_id)
    assert [a.username for a in service.list_admins()] == ["admin"]


def test_admins_persist(service, data_file):
    service.create_admin("Sara Khan", "0300-5550000", "sara", "desk-pass1")
    from app.repository import JsonFileRepository
    from app.services import GymService
    reloaded = GymService(JsonFileRepository(data_file), clock=service.clock)
    assert reloaded.authenticate("sara", "desk-pass1") is not None


def test_weekly_checkins_covers_seven_days(service):
    week = service.weekly_checkins()
    assert len(week) == 7
    assert week[-1]["day"] == service.today()
    assert max(d["percent"] for d in week) == 100


def test_login_throttle_blocks_then_expires():
    now = [0.0]
    throttle = LoginThrottle(max_attempts=3, window_seconds=60, clock=lambda: now[0])
    for _ in range(3):
        throttle.record_failure("k")
    assert throttle.retry_after("k") == 60
    now[0] = 61
    assert throttle.retry_after("k") == 0


def test_web_login_is_rate_limited(client):
    token = csrf_from(client.get("/login").text)
    for _ in range(5):
        client.post("/login", data={"username": "admin", "password": "bad", "csrf_token": token})
    blocked = client.post("/login", data={"username": "admin", "password": "admin123", "csrf_token": token})
    assert blocked.status_code == 429
    assert "Too many failed attempts" in blocked.text


def test_api_login_is_rate_limited(client):
    for _ in range(5):
        client.post("/api/v1/auth/login", json={"username": "admin", "password": "bad"})
    blocked = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_demo_password_banner_and_change(web):
    assert "You are using the demo password" in web.get("/").text
    response = web.post("/account/password", data={
        "csrf_token": web.csrf, "current_password": "admin123",
        "new_password": "n3w-password", "confirm_password": "n3w-password",
    })
    assert "Password changed." in response.text
    assert "You are using the demo password" not in response.text


def test_account_password_error_is_shown(web):
    response = web.post("/account/password", data={
        "csrf_token": web.csrf, "current_password": "nope",
        "new_password": "n3w-password", "confirm_password": "n3w-password",
    })
    assert response.status_code == 422
    assert "Current password is incorrect." in response.text


def test_account_add_admin_via_form(web):
    response = web.post("/account/admins", data={
        "csrf_token": web.csrf, "name": "Sara Khan", "phone": "0300-5550000",
        "username": "sara", "password": "desk-pass1",
    })
    assert "Admin &#39;sara&#39; added." in response.text or "Admin 'sara' added." in response.text
    assert "@sara" in response.text


def test_secret_key_is_persisted(tmp_path, monkeypatch):
    monkeypatch.delenv("GMS_SECRET_KEY", raising=False)
    data_file = tmp_path / "gym.json"
    first = load_secret_key(data_file)
    assert first == load_secret_key(data_file)
    monkeypatch.setenv("GMS_SECRET_KEY", "from-env")
    assert load_secret_key(data_file) == "from-env"
