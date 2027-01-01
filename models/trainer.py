from models.person import Person


class Trainer(Person):
    role = "trainer"

    def __init__(self, person_id, name, phone, specialization):
        super().__init__(person_id, name, phone)
        self.specialization = specialization

    @property
    def specialization(self):
        return self._specialization

    @specialization.setter
    def specialization(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("Specialization is required.")
        self._specialization = value

    def get_details(self):
        base = super().get_details()
        return f"{base} | Specialization: {self.specialization}"

    def to_dict(self):
        return {**super().to_dict(), "specialization": self.specialization}
