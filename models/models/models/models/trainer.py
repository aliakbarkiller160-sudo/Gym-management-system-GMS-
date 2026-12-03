from models.person import Person

class Trainer(Person):
    def __init__(self, person_id, name, phone, specialization):
        super().__init__(person_id, name, phone)
        self.specialization = specialization

    def get_details(self):
        base = super().get_details()
        return f"{base} | Specialization: {self.specialization}"
