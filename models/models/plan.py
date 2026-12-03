class MembershipPlan:
    def __init__(self, plan_name, duration_months, fee):
        self.plan_name = plan_name
        self.duration_months = duration_months
        self.fee = fee

    def __str__(self):
        return f"{self.plan_name} ({self.duration_months} Months - Rs. {self.fee})"
