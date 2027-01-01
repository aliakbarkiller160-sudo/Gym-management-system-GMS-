import json
import os
import tempfile
import threading
from abc import ABC, abstractmethod
from datetime import date, time
from pathlib import Path

from models.admin import Admin
from models.attendance import Attendance
from models.member import Member
from models.payment import Payment
from models.plan import MembershipPlan
from models.trainer import Trainer

SCHEMA_VERSION = 1
ID_PREFIXES = {
    "plan": "P-",
    "member": "M-",
    "trainer": "T-",
    "payment": "PAY-",
    "attendance": "A-",
    "admin": "ADM-",
}


class GymData:
    """In-memory collections, keyed by ID, that the service layer works on."""

    def __init__(self):
        self.counters = {name: 0 for name in ID_PREFIXES}
        self.admins = {}
        self.plans = {}
        self.trainers = {}
        self.members = {}
        self.payments = {}
        self.attendance = {}

    def next_id(self, kind):
        self.counters[kind] += 1
        return f"{ID_PREFIXES[kind]}{self.counters[kind]}"


class Repository(ABC):
    """Storage interface. Swap the implementation without touching services."""

    def __init__(self):
        self.lock = threading.RLock()

    @abstractmethod
    def load(self):
        """Return a GymData, or None if nothing has been stored yet."""

    @abstractmethod
    def save(self, data):
        """Persist a GymData."""


class MemoryRepository(Repository):
    def __init__(self):
        super().__init__()
        self._snapshot = None

    def load(self):
        return None if self._snapshot is None else from_json(self._snapshot)

    def save(self, data):
        self._snapshot = to_json(data)


class JsonFileRepository(Repository):
    def __init__(self, path):
        super().__init__()
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return None
        with self.path.open("r", encoding="utf-8") as handle:
            return from_json(json.load(handle))

    def save(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=self.path.parent, prefix=".gym-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(to_json(data), handle, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
        except BaseException:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise


def to_json(data):
    return {
        "version": SCHEMA_VERSION,
        "counters": dict(data.counters),
        "admins": [
            {"id": a.person_id, "name": a.name, "phone": a.phone,
             "username": a.username, "password_hash": a.password_hash}
            for a in data.admins.values()
        ],
        "plans": [p.to_dict() for p in data.plans.values()],
        "trainers": [
            {"id": t.person_id, "name": t.name, "phone": t.phone, "specialization": t.specialization}
            for t in data.trainers.values()
        ],
        "members": [
            {"id": m.person_id, "name": m.name, "phone": m.phone, "plan_id": m.plan_id,
             "trainer_id": m.trainer_id, "start_date": m.start_date.isoformat(),
             "expiry_date": m.expiry_date.isoformat() if m.expiry_date else None,
             "is_active": m.is_active}
            for m in data.members.values()
        ],
        "payments": [p.to_dict() for p in data.payments.values()],
        "attendance": [a.to_dict() for a in data.attendance.values()],
    }


def from_json(raw):
    version = raw.get("version")
    if version != SCHEMA_VERSION:
        raise ValueError(f"Unsupported data file version: {version!r}")

    data = GymData()
    data.counters.update(raw.get("counters", {}))

    for a in raw.get("admins", []):
        data.admins[a["id"]] = Admin(a["id"], a["name"], a["phone"], a["username"], a["password_hash"])
    for p in raw.get("plans", []):
        data.plans[p["id"]] = MembershipPlan(p["name"], p["duration_months"], p["fee"], plan_id=p["id"])
    for t in raw.get("trainers", []):
        data.trainers[t["id"]] = Trainer(t["id"], t["name"], t["phone"], t["specialization"])
    for m in raw.get("members", []):
        data.members[m["id"]] = Member(
            m["id"], m["name"], m["phone"],
            plan=data.plans.get(m.get("plan_id")),
            trainer_id=m.get("trainer_id"),
            start_date=date.fromisoformat(m["start_date"]),
            expiry_date=date.fromisoformat(m["expiry_date"]) if m.get("expiry_date") else None,
            is_active=m.get("is_active", True),
        )
    for p in raw.get("payments", []):
        data.payments[p["id"]] = Payment(
            p["id"], p["member_id"], p["amount"], date.fromisoformat(p["date"]), p["status"], p["method"]
        )
    for a in raw.get("attendance", []):
        data.attendance[a["id"]] = Attendance(
            a["id"], a["member_id"], date.fromisoformat(a["date"]),
            time.fromisoformat(a["check_in"]),
            time.fromisoformat(a["check_out"]) if a.get("check_out") else None,
        )
    return data
