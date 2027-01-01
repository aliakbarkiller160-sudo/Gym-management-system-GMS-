from datetime import date, datetime, time, timedelta
from functools import wraps

from app.repository import GymData, from_json, to_json
from models.admin import Admin, hash_password, normalize_username
from models.attendance import Attendance
from models.member import Member
from models.payment import Payment
from models.plan import MembershipPlan
from models.trainer import Trainer


DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


def _mutation(method):
    """Run a write under the repository lock and save only if it succeeds.

    On failure the in-memory data is replaced by a pre-write copy, so callers
    must look objects up again instead of holding references across writes.
    """

    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.repo.lock:
            backup = self.repo_snapshot()
            try:
                result = method(self, *args, **kwargs)
                self.repo.save(self.data)
            except Exception:
                self.data = backup
                raise
            return result

    return wrapper


class GymService:
    def __init__(self, repo, clock=datetime.now, seed=True):
        self.repo = repo
        self.clock = clock
        loaded = repo.load()
        if loaded is None:
            self.data = GymData()
            if seed:
                _seed(self.data, self.today())
            repo.save(self.data)
        else:
            self.data = loaded

    def repo_snapshot(self):
        return from_json(to_json(self.data))

    def today(self):
        return self.clock().date()

    def now_time(self):
        return self.clock().time().replace(second=0, microsecond=0)

    # ---------- lookups ----------
    def _get(self, collection, item_id, label):
        item = collection.get(item_id)
        if item is None:
            raise NotFoundError(f"{label} {item_id} not found.")
        return item

    def get_plan(self, plan_id):
        return self._get(self.data.plans, plan_id, "Plan")

    def get_trainer(self, trainer_id):
        return self._get(self.data.trainers, trainer_id, "Trainer")

    def get_member(self, member_id):
        return self._get(self.data.members, member_id, "Member")

    def get_payment(self, payment_id):
        return self._get(self.data.payments, payment_id, "Payment")

    # ---------- auth ----------
    def authenticate(self, username, password):
        username = (username or "").strip().lower()
        for admin in self.data.admins.values():
            if admin.username == username and admin.check_password(password):
                return admin
        return None

    def get_admin(self, admin_id):
        return self.data.admins.get(admin_id)

    def list_admins(self):
        return sorted(self.data.admins.values(), key=lambda a: a.username)

    @_mutation
    def create_admin(self, name, phone, username, password):
        username = normalize_username(username)
        if any(a.username == username for a in self.data.admins.values()):
            raise ConflictError(f"Username '{username}' is already taken.")
        admin = Admin(self.data.next_id("admin"), name, phone, username, hash_password(password))
        self.data.admins[admin.person_id] = admin
        return admin

    @_mutation
    def change_password(self, admin_id, current_password, new_password, confirm_password):
        admin = self._get(self.data.admins, admin_id, "Admin")
        if not admin.check_password(current_password):
            raise ValueError("Current password is incorrect.")
        if new_password != confirm_password:
            raise ValueError("New passwords do not match.")
        if new_password == current_password:
            raise ValueError("New password must be different from the current one.")
        if new_password == DEMO_PASSWORD:
            raise ValueError("Choose a password other than the demo password.")
        admin.set_password(new_password)
        return admin

    @_mutation
    def delete_admin(self, admin_id, acting_admin_id):
        self._get(self.data.admins, admin_id, "Admin")
        if admin_id == acting_admin_id:
            raise ConflictError("You cannot remove your own account.")
        if len(self.data.admins) <= 1:
            raise ConflictError("At least one admin account must remain.")
        del self.data.admins[admin_id]

    # ---------- plans ----------
    def list_plans(self):
        return sorted(self.data.plans.values(), key=lambda p: (p.duration_months, p.fee))

    @_mutation
    def create_plan(self, name, duration_months, fee):
        self._ensure_unique_plan_name(name)
        plan = MembershipPlan(name, duration_months, fee, plan_id=self.data.next_id("plan"))
        self.data.plans[plan.plan_id] = plan
        return plan

    @_mutation
    def update_plan(self, plan_id, name, duration_months, fee):
        plan = self.get_plan(plan_id)
        self._ensure_unique_plan_name(name, exclude=plan_id)
        plan.plan_name = name
        plan.duration_months = duration_months
        plan.fee = fee
        return plan

    @_mutation
    def delete_plan(self, plan_id):
        self.get_plan(plan_id)
        in_use = [m for m in self.data.members.values() if m.plan_id == plan_id]
        if in_use:
            raise ConflictError(f"Plan is assigned to {len(in_use)} member(s) and cannot be deleted.")
        del self.data.plans[plan_id]

    def _ensure_unique_plan_name(self, name, exclude=None):
        key = (name or "").strip().lower()
        for plan in self.data.plans.values():
            if plan.plan_id != exclude and plan.plan_name.lower() == key:
                raise ConflictError(f"A plan named '{plan.plan_name}' already exists.")

    # ---------- trainers ----------
    def list_trainers(self):
        return sorted(self.data.trainers.values(), key=lambda t: t.name.lower())

    def trainer_members(self, trainer_id):
        return [m for m in self.data.members.values() if m.trainer_id == trainer_id]

    @_mutation
    def create_trainer(self, name, phone, specialization):
        trainer = Trainer(self.data.next_id("trainer"), name, phone, specialization)
        self.data.trainers[trainer.person_id] = trainer
        return trainer

    @_mutation
    def update_trainer(self, trainer_id, name, phone, specialization):
        trainer = self.get_trainer(trainer_id)
        trainer.name = name
        trainer.phone = phone
        trainer.specialization = specialization
        return trainer

    @_mutation
    def delete_trainer(self, trainer_id):
        self.get_trainer(trainer_id)
        for member in self.trainer_members(trainer_id):
            member.trainer_id = None
        del self.data.trainers[trainer_id]

    # ---------- members ----------
    def list_members(self, q="", status=""):
        today = self.today()
        q = (q or "").strip().lower()
        result = []
        for member in self.data.members.values():
            if q and q not in member.name.lower() and q not in member.phone and q not in member.person_id.lower():
                continue
            if status and member.status_on(today) != status:
                continue
            result.append(member)
        return sorted(result, key=lambda m: m.name.lower())

    def _check_refs(self, plan_id, trainer_id):
        plan = self.get_plan(plan_id)
        if trainer_id:
            self.get_trainer(trainer_id)
        return plan

    def _ensure_unique_phone(self, phone, exclude=None):
        phone = (phone or "").strip()
        for member in self.data.members.values():
            if member.person_id != exclude and member.phone == phone:
                raise ConflictError(f"Phone {phone} is already used by {member.name} ({member.person_id}).")

    @_mutation
    def create_member(self, name, phone, plan_id, trainer_id=None, record_payment=True, method="cash"):
        plan = self._check_refs(plan_id, trainer_id)
        self._ensure_unique_phone(phone)
        member = Member(self.data.next_id("member"), name, phone, plan=plan,
                        trainer_id=trainer_id or None, start_date=self.today())
        self.data.members[member.person_id] = member
        self._add_payment(member.person_id, plan.fee, "paid" if record_payment else "pending", method)
        return member

    @_mutation
    def update_member(self, member_id, name, phone, trainer_id=None):
        member = self.get_member(member_id)
        if trainer_id:
            self.get_trainer(trainer_id)
        self._ensure_unique_phone(phone, exclude=member_id)
        member.name = name
        member.phone = phone
        member.trainer_id = trainer_id or None
        return member

    @_mutation
    def assign_trainer(self, member_id, trainer_id):
        member = self.get_member(member_id)
        if trainer_id:
            self.get_trainer(trainer_id)
        member.trainer_id = trainer_id or None
        return member

    @_mutation
    def renew_member(self, member_id, plan_id, record_payment=True, method="cash"):
        member = self.get_member(member_id)
        plan = self.get_plan(plan_id)
        member.renew(plan, self.today())
        self._add_payment(member_id, plan.fee, "paid" if record_payment else "pending", method)
        return member

    @_mutation
    def deactivate_member(self, member_id):
        member = self.get_member(member_id)
        member.deactivate()
        for record in self.data.attendance.values():
            if record.member_id == member_id and record.is_open:
                record.close(max(self.now_time(), record.check_in))
        return member

    # ---------- payments ----------
    def list_payments(self, member_id="", status=""):
        result = [
            p for p in self.data.payments.values()
            if (not member_id or p.member_id == member_id) and (not status or p.status == status)
        ]
        return sorted(result, key=lambda p: (p.paid_on, p.payment_id), reverse=True)

    def _add_payment(self, member_id, amount, status, method):
        payment = Payment(self.data.next_id("payment"), member_id, amount, self.today(), status, method)
        self.data.payments[payment.payment_id] = payment
        return payment

    @_mutation
    def record_payment(self, member_id, amount, status="paid", method="cash"):
        self.get_member(member_id)
        return self._add_payment(member_id, amount, status, method)

    @_mutation
    def mark_payment_paid(self, payment_id):
        payment = self.get_payment(payment_id)
        payment.mark_paid(self.today())
        return payment

    # ---------- attendance ----------
    def list_attendance(self, day=None, member_id=""):
        result = [
            a for a in self.data.attendance.values()
            if (day is None or a.day == day) and (not member_id or a.member_id == member_id)
        ]
        return sorted(result, key=lambda a: (a.day, a.check_in), reverse=True)

    def open_visit(self, member_id, day):
        for record in self.data.attendance.values():
            if record.member_id == member_id and record.day == day and record.is_open:
                return record
        return None

    @_mutation
    def check_in(self, member_id):
        member_id = (member_id or "").strip().upper()
        member = self.get_member(member_id)
        today = self.today()
        if not member.can_check_in(today):
            raise ConflictError(f"{member.name}'s membership is {member.status_on(today)}. Renew before check-in.")
        if self.open_visit(member_id, today):
            raise ConflictError(f"{member.name} is already checked in.")
        record = Attendance(self.data.next_id("attendance"), member_id, today, self.now_time())
        self.data.attendance[record.attendance_id] = record
        return record

    @_mutation
    def check_out(self, attendance_id):
        record = self._get(self.data.attendance, attendance_id, "Attendance record")
        record.close(self.now_time())
        return record

    # ---------- dashboard ----------
    def stats(self):
        today = self.today()
        members = list(self.data.members.values())
        active = [m for m in members if m.status_on(today) == "active"]
        expiring = [m for m in active if m.expiry_date <= today + timedelta(days=7)]
        pending = [p for p in self.data.payments.values() if p.status == "pending"]
        month_paid = [
            p for p in self.data.payments.values()
            if p.status == "paid" and p.paid_on.year == today.year and p.paid_on.month == today.month
        ]
        return {
            "total_members": len(members),
            "active_members": len(active),
            "expired_members": sum(1 for m in members if m.status_on(today) == "expired"),
            "expiring_7d": len(expiring),
            "expiring": sorted(expiring, key=lambda m: m.expiry_date),
            "pending_dues": sum(p.amount for p in pending),
            "pending_count": len(pending),
            "revenue_month": sum(p.amount for p in month_paid),
            "checkins_today": sum(1 for a in self.data.attendance.values() if a.day == today),
            "in_gym_now": sum(1 for a in self.data.attendance.values() if a.day == today and a.is_open),
            "plan_mix": self._plan_mix(active),
        }

    def _plan_mix(self, active):
        counts = {}
        for member in active:
            name = member.plan.plan_name if member.plan else "No plan"
            counts[name] = counts.get(name, 0) + 1
        total = len(active) or 1
        return [
            {"name": name, "count": count, "percent": round(count * 100 / total)}
            for name, count in sorted(counts.items(), key=lambda item: -item[1])
        ]

    def weekly_checkins(self):
        today = self.today()
        days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
        counts = {day: 0 for day in days}
        for record in self.data.attendance.values():
            if record.day in counts:
                counts[record.day] += 1
        peak = max(counts.values()) or 1
        return [
            {"day": day, "count": counts[day], "percent": round(counts[day] * 100 / peak)}
            for day in days
        ]


def _seed(data, today):
    admin = Admin(data.next_id("admin"), "Gym Admin", "0300-0000000", DEMO_USERNAME, hash_password(DEMO_PASSWORD))
    data.admins[admin.person_id] = admin

    plans = []
    for name, months, fee in (("Monthly Standard", 1, 3000), ("Quarterly", 3, 8000), ("Yearly", 12, 30000)):
        plan = MembershipPlan(name, months, fee, plan_id=data.next_id("plan"))
        data.plans[plan.plan_id] = plan
        plans.append(plan)

    trainers = []
    for name, phone, spec in (
        ("Usman Khan", "0321-7654321", "Strength & Conditioning"),
        ("Sana Malik", "0333-1112233", "Yoga & Mobility"),
    ):
        trainer = Trainer(data.next_id("trainer"), name, phone, spec)
        data.trainers[trainer.person_id] = trainer
        trainers.append(trainer)

    samples = (
        ("Ali Akbar", "0300-1234567", 0, 0, 10),
        ("Hamza Tariq", "0301-2223344", 1, 1, 40),
        ("Ayesha Noor", "0302-5556677", 0, None, 28),
        ("Bilal Ahmed", "0345-9988776", 0, 0, 45),
        ("Zara Sheikh", "0312-4445566", 2, 1, 100),
    )
    for name, phone, plan_idx, trainer_idx, started_days_ago in samples:
        plan = plans[plan_idx]
        start = today - timedelta(days=started_days_ago)
        member = Member(
            data.next_id("member"), name, phone, plan=plan,
            trainer_id=trainers[trainer_idx].person_id if trainer_idx is not None else None,
            start_date=start,
        )
        data.members[member.person_id] = member
        status = "pending" if name == "Bilal Ahmed" else "paid"
        payment = Payment(data.next_id("payment"), member.person_id, plan.fee, start, status, "cash")
        data.payments[payment.payment_id] = payment

    # A week of past visits so the dashboard chart has history.
    visit_pattern = (("M-1", "M-2", "M-5"), ("M-1", "M-3"), ("M-2", "M-5", "M-3", "M-1"), ("M-5",),
                     ("M-1", "M-2", "M-3"), ("M-2", "M-5"))
    for offset, member_ids in zip(range(6, 0, -1), visit_pattern):
        day = today - timedelta(days=offset)
        for slot, member_id in enumerate(member_ids):
            start = time(6 + slot * 2, 15 * (slot % 4))
            end = time(start.hour + 1, start.minute + 10)
            record = Attendance(data.next_id("attendance"), member_id, day, start, end)
            data.attendance[record.attendance_id] = record
