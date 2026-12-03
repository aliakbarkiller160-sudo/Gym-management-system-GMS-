from models.person import Person

class Member(Person):
    def __init__(self, person_id, name, phone, plan=None):
        super().__init__(person_id, name, phone)
        self.plan = plan
        self.is_active = True

    def get_details(self):
        base = super().get_details()
        plan_info = self.plan.plan_name if self.plan else "No Plan"
        return f"{base} | Plan: {plan_info} | Active: {self.is_active}"
