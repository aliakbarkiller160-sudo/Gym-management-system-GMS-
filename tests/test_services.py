import json
from datetime import datetime

import pytest

from app.repository import JsonFileRepository, MemoryRepository
from app.services import ConflictError, GymService, NotFoundError


def test_seed_data_written_to_json(service, data_file):
    raw = json.loads(data_file.read_text(encoding="utf-8"))
    assert raw["version"] == 1
    assert len(raw["members"]) == 5
    assert "admin123" not in data_file.read_text(encoding="utf-8")


def test_data_survives_restart(service, data_file, clock):
    member = service.create_member("New Person", "0311-0000001", "P-1")
    reloaded = GymService(JsonFileRepository(data_file), clock=clock)
    again = reloaded.get_member(member.person_id)
    assert again.name == "New Person"
    assert again.plan.plan_name == "Monthly Standard"
    assert reloaded.data.next_id("member") == "M-7"


def test_failed_write_is_rolled_back(service, data_file):
    before = data_file.read_text(encoding="utf-8")
    with pytest.raises(ConflictError):
        service.create_member("Dup", "0300-1234567", "P-1")
    assert data_file.read_text(encoding="utf-8") == before
    assert len(service.data.members) == 5
    assert service.data.counters["member"] == 5


def test_create_member_records_payment(service):
    member = service.create_member("Cash Payer", "0311-0000002", "P-2", record_payment=False)
    payments = service.list_payments(member_id=member.person_id)
    assert len(payments) == 1 and payments[0].status == "pending" and payments[0].amount == 8000


def test_unknown_references_raise(service):
    with pytest.raises(NotFoundError):
        service.create_member("X", "0311-0000003", "P-99")
    with pytest.raises(NotFoundError):
        service.create_member("X", "0311-0000003", "P-1", trainer_id="T-99")


def test_check_in_rules(service, clock):
    record = service.check_in("m-1")
    assert record.member_id == "M-1"
    with pytest.raises(ConflictError, match="already checked in"):
        service.check_in("M-1")
    clock.now = datetime(2027, 1, 15, 10, 30)
    closed = service.check_out(record.attendance_id)
    assert closed.duration_minutes == 90
    service.check_in("M-1")


def test_expired_member_cannot_check_in(service):
    # M-4 Bilal started 45 days ago on a 1-month plan
    assert service.get_member("M-4").status_on(service.today()) == "expired"
    with pytest.raises(ConflictError, match="expired"):
        service.check_in("M-4")


def test_plan_in_use_cannot_be_deleted(service):
    with pytest.raises(ConflictError):
        service.delete_plan("P-1")
    plan = service.create_plan("Trial", 1, 500)
    service.delete_plan(plan.plan_id)
    with pytest.raises(ConflictError):
        service.create_plan("monthly standard", 1, 100)


def test_deleting_trainer_unassigns_members(service):
    assert service.trainer_members("T-1")
    service.delete_trainer("T-1")
    assert all(m.trainer_id != "T-1" for m in service.data.members.values())


def test_deactivate_closes_open_visit(service):
    record = service.check_in("M-1")
    service.deactivate_member("M-1")
    assert not record.is_open
    with pytest.raises(ConflictError):
        service.check_in("M-1")


def test_stats(service):
    stats = service.stats()
    assert stats["total_members"] == 5
    assert stats["pending_dues"] == 3000
    assert stats["expired_members"] == 1


def test_memory_repository_works_without_files(clock):
    service = GymService(MemoryRepository(), clock=clock)
    service.create_trainer("Temp", "0311-0000009", "Boxing")
    assert len(service.list_trainers()) == 3
