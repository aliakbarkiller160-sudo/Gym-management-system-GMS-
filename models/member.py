from datetime import date

from models.person import Person


class Member(Person):
    role = "member"

    def __init__(self, person_id, name, phone, plan=None, trainer_id=None,
                 start_date=None, expiry_date=None, is_active=True):
        super().__init__(person_id, name, phone)
        self.plan = plan
        self.trainer_id = trainer_id
        self.start_date = start_date or date.today()
        if expiry_date is None and plan is not None:
            expiry_date = plan.expiry_from(self.start_date)
        self.expiry_date = expiry_date
        self.is_active = is_active

    @property
    def plan_id(self):
        return self.plan.plan_id if self.plan else None

    def status_on(self, today):
        if not self.is_active:
            return "inactive"
        if self.expiry_date is None or self.expiry_date < today:
            return "expired"
        return "active"

    @property
    def status(self):
        return self.status_on(date.today())

    def days_left(self, today=None):
        if self.expiry_date is None:
            return 0
        return max((self.expiry_date - (today or date.today())).days, 0)

    def can_check_in(self, today=None):
        return self.status_on(today or date.today()) == "active"

    def renew(self, plan, today=None):
        """Extend from the current expiry if still valid, otherwise from today."""
        today = today or date.today()
        if self.expiry_date and self.expiry_date >= today and self.is_active:
            base = self.expiry_date
        else:
            base = today
        self.plan = plan
        self.expiry_date = plan.expiry_from(base)
        self.is_active = True

    def deactivate(self):
        self.is_active = False

    def get_details(self):
        base = super().get_details()
        plan_info = self.plan.plan_name if self.plan else "No Plan"
        return f"{base} | Plan: {plan_info} | Active: {self.is_active}"

    def to_dict(self):
        return {
            **super().to_dict(),
            "plan_id": self.plan_id,
            "trainer_id": self.trainer_id,
            "start_date": self.start_date.isoformat(),
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "is_active": self.is_active,
            "status": self.status,
        }
