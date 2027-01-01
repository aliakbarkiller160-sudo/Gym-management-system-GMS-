from datetime import date

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.security import csrf_protect, current_admin, flash, get_service
from app.services import ConflictError, NotFoundError
from app.templating import templates

public = APIRouter()
router = APIRouter(dependencies=[Depends(current_admin)])
post = dict(dependencies=[Depends(csrf_protect)])


def _redirect(url):
    return RedirectResponse(url, status_code=303)


def _attempt(request, action, success, redirect_to, fail_to=None):
    try:
        result = action()
    except (ValueError, ConflictError, NotFoundError) as exc:
        flash(request, str(exc), "error")
        return _redirect(fail_to or redirect_to), None
    flash(request, success(result) if callable(success) else success)
    return _redirect(redirect_to(result) if callable(redirect_to) else redirect_to), result


def _safe_next(value):
    return value if value.startswith("/") and not value.startswith("//") else "/"


# ---------- auth ----------
@public.get("/login")
def login_page(request: Request, next: str = "/"):
    if request.session.get("admin_id"):
        return _redirect("/")
    return templates.TemplateResponse(request, "login.html", {"next": _safe_next(next)})


@public.post("/login", **post)
def login(request: Request, username: str = Form(""), password: str = Form(""), next: str = Form("/"),
          service=Depends(get_service)):
    admin = service.authenticate(username, password)
    if admin is None:
        return templates.TemplateResponse(
            request, "login.html",
            {"error": "Invalid username or password.", "username": username, "next": _safe_next(next)},
            status_code=401,
        )
    request.session.clear()
    request.session["admin_id"] = admin.person_id
    return _redirect(_safe_next(next))


@public.post("/logout", **post)
def logout(request: Request):
    request.session.clear()
    return _redirect("/login")


# ---------- dashboard ----------
@router.get("/")
def dashboard(request: Request, service=Depends(get_service)):
    return templates.TemplateResponse(request, "dashboard.html", {
        "stats": service.stats(),
        "recent_payments": service.list_payments()[:6],
        "today_visits": service.list_attendance(service.today())[:6],
    })


# ---------- members ----------
@router.get("/members")
def members(request: Request, q: str = "", status: str = "", service=Depends(get_service)):
    return templates.TemplateResponse(request, "members/list.html", {
        "members": service.list_members(q, status), "q": q, "status": status,
    })


def _member_form(request, service, member=None, values=None, error=None, status_code=200):
    return templates.TemplateResponse(request, "members/form.html", {
        "member": member,
        "values": values or {},
        "error": error,
        "plans": service.list_plans(),
        "trainers": service.list_trainers(),
    }, status_code=status_code)


@router.get("/members/new")
def member_new(request: Request, service=Depends(get_service)):
    return _member_form(request, service)


@router.post("/members/new", **post)
def member_create(request: Request, name: str = Form(""), phone: str = Form(""), plan_id: str = Form(""),
                  trainer_id: str = Form(""), paid: str = Form(""), method: str = Form("cash"),
                  service=Depends(get_service)):
    values = {"name": name, "phone": phone, "plan_id": plan_id, "trainer_id": trainer_id,
              "paid": bool(paid), "method": method}
    try:
        member = service.create_member(name, phone, plan_id, trainer_id or None, bool(paid), method)
    except (ValueError, ConflictError, NotFoundError) as exc:
        return _member_form(request, service, values=values, error=str(exc), status_code=422)
    flash(request, f"{member.name} registered as {member.person_id}.")
    return _redirect(f"/members/{member.person_id}")


@router.get("/members/{member_id}")
def member_detail(request: Request, member_id: str, service=Depends(get_service)):
    member = service.get_member(member_id)
    return templates.TemplateResponse(request, "members/detail.html", {
        "member": member,
        "trainer": service.data.trainers.get(member.trainer_id),
        "plans": service.list_plans(),
        "trainers": service.list_trainers(),
        "payments": service.list_payments(member_id=member_id),
        "visits": service.list_attendance(member_id=member_id)[:20],
        "open_visit": service.open_visit(member_id, service.today()),
    })


@router.get("/members/{member_id}/edit")
def member_edit(request: Request, member_id: str, service=Depends(get_service)):
    member = service.get_member(member_id)
    values = {"name": member.name, "phone": member.phone, "trainer_id": member.trainer_id or ""}
    return _member_form(request, service, member=member, values=values)


@router.post("/members/{member_id}/edit", **post)
def member_update(request: Request, member_id: str, name: str = Form(""), phone: str = Form(""),
                  trainer_id: str = Form(""), service=Depends(get_service)):
    member = service.get_member(member_id)
    try:
        service.update_member(member_id, name, phone, trainer_id or None)
    except (ValueError, ConflictError, NotFoundError) as exc:
        values = {"name": name, "phone": phone, "trainer_id": trainer_id}
        return _member_form(request, service, member=member, values=values, error=str(exc), status_code=422)
    flash(request, "Member updated.")
    return _redirect(f"/members/{member_id}")


@router.post("/members/{member_id}/renew", **post)
def member_renew(request: Request, member_id: str, plan_id: str = Form(""), paid: str = Form(""),
                 method: str = Form("cash"), service=Depends(get_service)):
    response, _ = _attempt(
        request, lambda: service.renew_member(member_id, plan_id, bool(paid), method),
        lambda m: f"Membership renewed until {m.expiry_date:%d %b %Y}.", f"/members/{member_id}",
    )
    return response


@router.post("/members/{member_id}/trainer", **post)
def member_assign_trainer(request: Request, member_id: str, trainer_id: str = Form(""),
                          service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.assign_trainer(member_id, trainer_id or None),
                           "Trainer updated.", f"/members/{member_id}")
    return response


@router.post("/members/{member_id}/deactivate", **post)
def member_deactivate(request: Request, member_id: str, service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.deactivate_member(member_id),
                           "Member deactivated.", f"/members/{member_id}")
    return response


# ---------- plans ----------
@router.get("/plans")
def plans(request: Request, service=Depends(get_service)):
    counts = {}
    for member in service.data.members.values():
        counts[member.plan_id] = counts.get(member.plan_id, 0) + 1
    return templates.TemplateResponse(request, "plans.html", {"plans": service.list_plans(), "counts": counts})


@router.post("/plans", **post)
def plan_create(request: Request, name: str = Form(""), duration_months: str = Form(""), fee: str = Form(""),
                service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.create_plan(name, duration_months, fee),
                           lambda p: f"Plan '{p.plan_name}' created.", "/plans")
    return response


@router.post("/plans/{plan_id}/edit", **post)
def plan_update(request: Request, plan_id: str, name: str = Form(""), duration_months: str = Form(""),
                fee: str = Form(""), service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.update_plan(plan_id, name, duration_months, fee),
                           "Plan updated.", "/plans")
    return response


@router.post("/plans/{plan_id}/delete", **post)
def plan_delete(request: Request, plan_id: str, service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.delete_plan(plan_id), "Plan deleted.", "/plans")
    return response


# ---------- trainers ----------
@router.get("/trainers")
def trainers(request: Request, service=Depends(get_service)):
    rows = [(t, service.trainer_members(t.person_id)) for t in service.list_trainers()]
    return templates.TemplateResponse(request, "trainers.html", {"rows": rows})


@router.post("/trainers", **post)
def trainer_create(request: Request, name: str = Form(""), phone: str = Form(""), specialization: str = Form(""),
                   service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.create_trainer(name, phone, specialization),
                           lambda t: f"Trainer {t.name} added.", "/trainers")
    return response


@router.post("/trainers/{trainer_id}/edit", **post)
def trainer_update(request: Request, trainer_id: str, name: str = Form(""), phone: str = Form(""),
                   specialization: str = Form(""), service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.update_trainer(trainer_id, name, phone, specialization),
                           "Trainer updated.", "/trainers")
    return response


@router.post("/trainers/{trainer_id}/delete", **post)
def trainer_delete(request: Request, trainer_id: str, service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.delete_trainer(trainer_id),
                           "Trainer removed. Their members are now unassigned.", "/trainers")
    return response


# ---------- payments ----------
@router.get("/payments")
def payments(request: Request, status: str = "", member_id: str = "", service=Depends(get_service)):
    items = service.list_payments(member_id, status)
    return templates.TemplateResponse(request, "payments.html", {
        "payments": items,
        "status": status,
        "member_id": member_id,
        "members": service.list_members(),
        "total": sum(p.amount for p in items),
    })


@router.post("/payments", **post)
def payment_create(request: Request, member_id: str = Form(""), amount: str = Form(""),
                   status: str = Form("paid"), method: str = Form("cash"), service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.record_payment(member_id, amount, status, method),
                           lambda p: f"Payment {p.payment_id} recorded.", "/payments")
    return response


@router.post("/payments/{payment_id}/mark-paid", **post)
def payment_mark_paid(request: Request, payment_id: str, next: str = Form("/payments"),
                      service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.mark_payment_paid(payment_id),
                           "Payment marked as paid.", _safe_next(next))
    return response


# ---------- attendance ----------
@router.get("/attendance")
def attendance(request: Request, day: str = "", service=Depends(get_service)):
    try:
        selected = date.fromisoformat(day) if day else service.today()
    except ValueError:
        selected = service.today()
    return templates.TemplateResponse(request, "attendance.html", {
        "visits": service.list_attendance(selected),
        "selected": selected,
        "is_today": selected == service.today(),
        "members": {m.person_id: m for m in service.data.members.values()},
    })


@router.post("/attendance/check-in", **post)
def attendance_check_in(request: Request, member_id: str = Form(""), next: str = Form("/attendance"),
                        service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.check_in(member_id),
                           lambda a: f"{service.get_member(a.member_id).name} checked in at {a.check_in:%H:%M}.",
                           _safe_next(next))
    return response


@router.post("/attendance/{attendance_id}/check-out", **post)
def attendance_check_out(request: Request, attendance_id: str, next: str = Form("/attendance"),
                         service=Depends(get_service)):
    response, _ = _attempt(request, lambda: service.check_out(attendance_id),
                           lambda a: f"Checked out at {a.check_out:%H:%M}.", _safe_next(next))
    return response
