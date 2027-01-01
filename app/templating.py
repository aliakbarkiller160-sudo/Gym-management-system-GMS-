from datetime import date

from fastapi.templating import Jinja2Templates

from app.config import BASE_DIR
from app.security import csrf_token, pop_flashes

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


def _money(value):
    return f"Rs. {int(value):,}"


def _nice_date(value):
    return value.strftime("%d %b %Y") if value else "-"


def _context(request):
    service = request.app.state.service
    admin_id = request.session.get("admin_id")
    return {
        "admin": service.get_admin(admin_id) if admin_id else None,
        "csrf_token": csrf_token(request),
        "flashes": pop_flashes(request),
        "today": service.today(),
        "path": request.url.path,
    }


templates.env.filters["money"] = _money
templates.env.filters["nice_date"] = _nice_date
templates.env.globals["date"] = date
templates.context_processors.append(_context)
