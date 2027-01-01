import calendar
from datetime import date


def _whole_number(value, label, minimum):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a whole number.") from None
    if number < minimum:
        raise ValueError(f"{label} must be at least {minimum}.")
    return number


def add_months(start, months):
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


class MembershipPlan:
    def __init__(self, plan_name, duration_months, fee, plan_id=None):
        self.plan_id = plan_id
        self.plan_name = plan_name
        self.duration_months = duration_months
        self.fee = fee

    @property
    def plan_name(self):
        return self._plan_name

    @plan_name.setter
    def plan_name(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("Plan name is required.")
        self._plan_name = value

    @property
    def duration_months(self):
        return self._duration_months

    @duration_months.setter
    def duration_months(self, value):
        self._duration_months = _whole_number(value, "Duration (months)", 1)

    @property
    def fee(self):
        return self._fee

    @fee.setter
    def fee(self, value):
        self._fee = _whole_number(value, "Fee", 1)

    def expiry_from(self, start):
        return add_months(start, self.duration_months)

    def __str__(self):
        return f"{self.plan_name} ({self.duration_months} Months - Rs. {self.fee})"

    def to_dict(self):
        return {
            "id": self.plan_id,
            "name": self.plan_name,
            "duration_months": self.duration_months,
            "fee": self.fee,
        }
