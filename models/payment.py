from datetime import date

from models.plan import _whole_number


class Payment:
    STATUSES = ("paid", "pending")
    METHODS = ("cash", "card", "bank")

    def __init__(self, payment_id, member_id, amount, paid_on=None, status="paid", method="cash"):
        if status not in self.STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(self.STATUSES)}.")
        if method not in self.METHODS:
            raise ValueError(f"Method must be one of: {', '.join(self.METHODS)}.")
        self._payment_id = payment_id
        self._member_id = member_id
        self._amount = _whole_number(amount, "Amount", 1)
        self._paid_on = paid_on or date.today()
        self._status = status
        self._method = method

    @property
    def payment_id(self):
        return self._payment_id

    @property
    def member_id(self):
        return self._member_id

    @property
    def amount(self):
        return self._amount

    @property
    def paid_on(self):
        return self._paid_on

    @property
    def status(self):
        return self._status

    @property
    def method(self):
        return self._method

    def mark_paid(self, on=None):
        if self._status == "paid":
            raise ValueError("Payment is already paid.")
        self._status = "paid"
        self._paid_on = on or date.today()

    def to_dict(self):
        return {
            "id": self._payment_id,
            "member_id": self._member_id,
            "amount": self._amount,
            "date": self._paid_on.isoformat(),
            "status": self._status,
            "method": self._method,
        }
