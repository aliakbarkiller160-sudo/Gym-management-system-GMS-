class Person:
    def __init__(self, person_id, name, phone):
        self._person_id = person_id
        self._name = name
        self._phone = phone

    def get_details(self):
        return f"ID: {self._person_id} | Name: {self._name} | Phone: {self._phone}"
