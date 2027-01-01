from datetime import date, timedelta

from fastapi.templating import Jinja2Templates
from jinja2 import pass_context

from app.config import BASE_DIR
from app.icons import ICONS
from app.security import csrf_token, pop_flashes

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


def _money(value):
    return f"Rs. {int(value):,}"


def _nice_date(value):
    return value.strftime("%d %b %Y") if value else "-"


def _initials(name):
    parts = (name or "").split()
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _tone(name, count):
    return sum(map(ord, name or "")) % count


@pass_context
def _relative(ctx, value):
    if value is None:
        return "-"
    delta = (value - ctx["today"]).days
    if delta == 0:
        return "today"
    if delta == 1:
        return "tomorrow"
    if delta == -1:
        return "yesterday"
    return f"in {delta} days" if delta > 0 else f"{-delta} days ago"


def _context(request):
    service = request.app.state.service
    admin_id = request.session.get("admin_id")
    now = service.clock()
    return {
        "admin": service.get_admin(admin_id) if admin_id else None,
        "csrf_token": csrf_token(request),
        "flashes": pop_flashes(request),
        "weak_password": request.session.get("weak_password", False),
        "today": now.date(),
        "now": now,
        "path": request.url.path,
    }


templates.env.filters["money"] = _money
templates.env.filters["nice_date"] = _nice_date
templates.env.filters["initials"] = _initials
templates.env.filters["tone"] = _tone
templates.env.filters["relative"] = _relative
templates.env.filters["days"] = lambda n: timedelta(days=n)
templates.env.globals["date"] = date
templates.env.globals["ICONS"] = ICONS
templates.context_processors.append(_context)
