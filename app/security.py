import secrets

from fastapi import Form, HTTPException, Request


class LoginRequired(Exception):
    pass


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


def current_admin(request: Request):
    service = request.app.state.service
    admin_id = request.session.get("admin_id")
    admin = service.get_admin(admin_id) if admin_id else None
    if admin is None:
        raise LoginRequired()
    return admin


def api_admin(request: Request):
    service = request.app.state.service
    admin_id = request.session.get("admin_id")
    admin = service.get_admin(admin_id) if admin_id else None
    if admin is None:
        raise HTTPException(status_code=401, detail="Not logged in.")
    return admin


def flash(request, message, kind="success"):
    request.session.setdefault("flashes", []).append({"message": message, "kind": kind})


def pop_flashes(request):
    return request.session.pop("flashes", [])
