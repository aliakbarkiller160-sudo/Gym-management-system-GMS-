from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import api, config, web
from app.repository import JsonFileRepository
from app.security import LoginRequired, LoginThrottle
from app.services import ConflictError, GymService, NotFoundError
from app.templating import templates


def _is_api(request):
    return request.url.path.startswith("/api/")


def create_app(repo=None, clock=None, secret_key=None):
    app = FastAPI(title="Gym Management System", version="0.2.0")
    kwargs = {"clock": clock} if clock else {}
    app.state.service = GymService(repo or JsonFileRepository(config.DATA_FILE), **kwargs)
    app.state.login_throttle = LoginThrottle()

    app.add_middleware(
        SessionMiddleware,
        secret_key=secret_key or config.load_secret_key(),
        same_site="lax",
        https_only=config.HTTPS_ONLY,
        max_age=60 * 60 * 12,
    )
    app.mount("/static", StaticFiles(directory=str(config.BASE_DIR / "app" / "static")), name="static")
    app.include_router(api.router)
    app.include_router(api.protected)
    app.include_router(web.public)
    app.include_router(web.router)

    @app.get("/favicon.ico", include_in_schema=False)
    def _favicon():
        return RedirectResponse("/static/favicon.svg", status_code=301)

    @app.exception_handler(LoginRequired)
    async def _login_required(request: Request, exc):
        return RedirectResponse(f"/login?next={request.url.path}", status_code=303)

    def _error(request, status, message, headers=None):
        if _is_api(request):
            return JSONResponse({"detail": message}, status_code=status, headers=headers)
        return templates.TemplateResponse(
            request, "error.html", {"status": status, "message": message}, status_code=status, headers=headers
        )

    @app.exception_handler(NotFoundError)
    async def _not_found(request: Request, exc):
        return _error(request, 404, str(exc))

    @app.exception_handler(ConflictError)
    async def _conflict(request: Request, exc):
        return _error(request, 409, str(exc))

    @app.exception_handler(ValueError)
    async def _invalid(request: Request, exc):
        return _error(request, 422, str(exc))

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc):
        if exc.status_code == 404 and not _is_api(request):
            return _error(request, 404, "Page not found.")
        return _error(request, exc.status_code, exc.detail, getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc):
        if _is_api(request):
            return JSONResponse({"detail": exc.errors()}, status_code=422)
        return _error(request, 422, "Some fields are missing or invalid.")

    return app


app = create_app()
