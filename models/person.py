import re
from abc import ABC, abstractmethod

_PHONE_RE = re.compile(r"^\+?[0-9][0-9\- ]{6,18}$")


class Person(ABC):
    def __init__(self, person_id, name, phone):
        self._person_id = person_id
        self.name = name
        self.phone = phone

    @property
    def person_id(self):
        return self._person_id

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = (value or "").strip()
        if not value:
            raise ValueError("Name is required.")
        self._name = value

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value):
        value = (value or "").strip()
        if not _PHONE_RE.match(value):
            raise ValueError("Enter a valid phone number, e.g. 0300-1234567.")
        self._phone = value

    @property
    @abstractmethod
    def role(self):
        """Role name of the person, e.g. 'member' or 'trainer'."""

    def get_details(self):
        return f"ID: {self._person_id} | Name: {self._name} | Phone: {self._phone}"

    def to_dict(self):
        return {"id": self._person_id, "name": self._name, "phone": self._phone, "role": self.role}
