import secrets
import threading
import time

from fastapi import Form, HTTPException, Request


class LoginRequired(Exception):
    pass


class LoginThrottle:
    """Blocks a client+username pair after repeated failed logins."""

    def __init__(self, max_attempts=5, window_seconds=300, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self.clock = clock
        self._failures = {}
        self._lock = threading.Lock()

    def _recent(self, key):
        cutoff = self.clock() - self.window
        attempts = [t for t in self._failures.get(key, []) if t > cutoff]
        if attempts:
            self._failures[key] = attempts
        else:
            self._failures.pop(key, None)
        return attempts

    def retry_after(self, key):
        with self._lock:
            attempts = self._recent(key)
            if len(attempts) < self.max_attempts:
                return 0
            return max(1, int(attempts[0] + self.window - self.clock()))

    def record_failure(self, key):
        with self._lock:
            self._recent(key)
            self._failures.setdefault(key, []).append(self.clock())

    def reset(self, key):
        with self._lock:
            self._failures.pop(key, None)


def throttle_key(request, username):
    host = request.client.host if request.client else "unknown"
    return f"{host}|{(username or '').strip().lower()}"


def csrf_token(request):
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def csrf_protect(request: Request, csrf_token_field: str = Form("", alias="csrf_token")):
    expected = request.session.get("csrf")
    if not expected or not secrets.compare_digest(expected, csrf_token_field):
        raise HTTPException(status_code=400, detail="Invalid or missing form token. Reload the page and try again.")


def get_service(request: Request):
    return request.app.state.service


def _session_admin(request):
    admin_id = request.session.get("admin_id")
    return request.app.state.service.get_admin(admin_id) if admin_id else None


def current_admin(request: Request):
    admin = _session_admin(request)
    if admin is None:
        raise LoginRequired()
    return admin


def api_admin(request: Request):
    admin = _session_admin(request)
    if admin is None:
        raise HTTPException(status_code=401, detail="Not logged in.")
    return admin


def start_session(request, admin, password, demo_password):
    request.session.clear()
    request.session["admin_id"] = admin.person_id
    request.session["weak_password"] = password == demo_password


def flash(request, message, kind="success"):
    request.session.setdefault("flashes", []).append({"message": message, "kind": kind})


def pop_flashes(request):
    return request.session.pop("flashes", [])
