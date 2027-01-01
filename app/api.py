from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.security import api_admin, get_service, start_session, throttle_key
from app.services import DEMO_PASSWORD

router = APIRouter(prefix="/api/v1", tags=["api"])
protected = APIRouter(prefix="/api/v1", tags=["api"], dependencies=[Depends(api_admin)])


class LoginIn(BaseModel):
    username: str
    password: str


class PlanIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    duration_months: int = Field(ge=1, le=60)
    fee: int = Field(ge=1)


class TrainerIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str
    specialization: str = Field(min_length=1, max_length=80)


class MemberCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str
    plan_id: str
    trainer_id: Optional[str] = None
    paid: bool = True
    method: Literal["cash", "card", "bank"] = "cash"


class MemberUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    phone: str
    trainer_id: Optional[str] = None


class AssignTrainerIn(BaseModel):
    trainer_id: Optional[str] = None


class RenewIn(BaseModel):
    plan_id: str
    paid: bool = True
    method: Literal["cash", "card", "bank"] = "cash"


class PaymentIn(BaseModel):
    member_id: str
    amount: int = Field(ge=1)
    status: Literal["paid", "pending"] = "paid"
    method: Literal["cash", "card", "bank"] = "cash"


class CheckInIn(BaseModel):
    member_id: str


def _page(items, page, page_size):
    start = (page - 1) * page_size
    return {
        "items": [i.to_dict() for i in items[start:start + page_size]],
        "total": len(items),
        "page": page,
        "page_size": page_size,
    }


@router.post("/auth/login")
def login(body: LoginIn, request: Request, service=Depends(get_service)):
    throttle = request.app.state.login_throttle
    key = throttle_key(request, body.username)
    wait = throttle.retry_after(key)
    if wait:
        raise HTTPException(status_code=429, detail="Too many failed attempts.", headers={"Retry-After": str(wait)})
    admin = service.authenticate(body.username, body.password)
    if admin is None:
        throttle.record_failure(key)
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    throttle.reset(key)
    start_session(request, admin, body.password, DEMO_PASSWORD)
    return {"role": admin.role, "user_id": admin.person_id}


@router.post("/auth/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@protected.get("/dashboard/stats")
def dashboard_stats(service=Depends(get_service)):
    stats = service.stats()
    stats["expiring"] = [m.to_dict() for m in stats["expiring"]]
    return stats


@protected.get("/plans")
def list_plans(service=Depends(get_service)):
    return [p.to_dict() for p in service.list_plans()]


@protected.post("/plans", status_code=201)
def create_plan(body: PlanIn, service=Depends(get_service)):
    return service.create_plan(body.name, body.duration_months, body.fee).to_dict()


@protected.put("/plans/{plan_id}")
def update_plan(plan_id: str, body: PlanIn, service=Depends(get_service)):
    return service.update_plan(plan_id, body.name, body.duration_months, body.fee).to_dict()


@protected.delete("/plans/{plan_id}", status_code=204)
def delete_plan(plan_id: str, service=Depends(get_service)):
    service.delete_plan(plan_id)


@protected.get("/trainers")
def list_trainers(service=Depends(get_service)):
    return [t.to_dict() for t in service.list_trainers()]


@protected.post("/trainers", status_code=201)
def create_trainer(body: TrainerIn, service=Depends(get_service)):
    return service.create_trainer(body.name, body.phone, body.specialization).to_dict()


@protected.get("/trainers/{trainer_id}")
def get_trainer(trainer_id: str, service=Depends(get_service)):
    return service.get_trainer(trainer_id).to_dict()


@protected.put("/trainers/{trainer_id}")
def update_trainer(trainer_id: str, body: TrainerIn, service=Depends(get_service)):
    return service.update_trainer(trainer_id, body.name, body.phone, body.specialization).to_dict()


@protected.delete("/trainers/{trainer_id}", status_code=204)
def delete_trainer(trainer_id: str, service=Depends(get_service)):
    service.delete_trainer(trainer_id)


@protected.get("/members")
def list_members(
    q: str = "",
    status: Literal["", "active", "expired", "inactive"] = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service=Depends(get_service),
):
    return _page(service.list_members(q, status), page, page_size)


@protected.post("/members", status_code=201)
def create_member(body: MemberCreate, service=Depends(get_service)):
    member = service.create_member(body.name, body.phone, body.plan_id, body.trainer_id, body.paid, body.method)
    return member.to_dict()


@protected.get("/members/{member_id}")
def get_member(member_id: str, service=Depends(get_service)):
    return service.get_member(member_id).to_dict()


@protected.put("/members/{member_id}")
def update_member(member_id: str, body: MemberUpdate, service=Depends(get_service)):
    return service.update_member(member_id, body.name, body.phone, body.trainer_id).to_dict()


@protected.delete("/members/{member_id}")
def deactivate_member(member_id: str, service=Depends(get_service)):
    return service.deactivate_member(member_id).to_dict()


@protected.post("/members/{member_id}/assign-trainer")
def assign_trainer(member_id: str, body: AssignTrainerIn, service=Depends(get_service)):
    return service.assign_trainer(member_id, body.trainer_id).to_dict()


@protected.post("/members/{member_id}/renew")
def renew_member(member_id: str, body: RenewIn, service=Depends(get_service)):
    return service.renew_member(member_id, body.plan_id, body.paid, body.method).to_dict()


@protected.get("/payments")
def list_payments(
    member_id: str = "",
    status: Literal["", "paid", "pending"] = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service=Depends(get_service),
):
    return _page(service.list_payments(member_id, status), page, page_size)


@protected.post("/payments", status_code=201)
def record_payment(body: PaymentIn, service=Depends(get_service)):
    return service.record_payment(body.member_id, body.amount, body.status, body.method).to_dict()


@protected.post("/payments/{payment_id}/mark-paid")
def mark_paid(payment_id: str, service=Depends(get_service)):
    return service.mark_payment_paid(payment_id).to_dict()


@protected.get("/attendance")
def list_attendance(
    day: Optional[date] = Query(None, alias="date"),
    member_id: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    service=Depends(get_service),
):
    return _page(service.list_attendance(day, member_id), page, page_size)


@protected.post("/attendance/check-in", status_code=201)
def check_in(body: CheckInIn, service=Depends(get_service)):
    return service.check_in(body.member_id).to_dict()


@protected.post("/attendance/{attendance_id}/check-out")
def check_out(attendance_id: str, service=Depends(get_service)):
    return service.check_out(attendance_id).to_dict()
