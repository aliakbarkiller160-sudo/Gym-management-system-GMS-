from datetime import date, time

import pytest

from models.admin import Admin, hash_password
from models.attendance import Attendance
from models.member import Member
from models.payment import Payment
from models.person import Person
from models.plan import MembershipPlan, add_months
from models.trainer import Trainer


def test_person_is_abstract():
    with pytest.raises(TypeError):
        Person("X-1", "Someone", "0300-1234567")


def test_inheritance_and_polymorphism():
    plan = MembershipPlan("Monthly", 1, 3000, plan_id="P-1")
    people = [
        Member("M-1", "Ali", "0300-1234567", plan, start_date=date(2027, 1, 1)),
        Trainer("T-1", "Usman", "0321-7654321", "Strength"),
    ]
    assert all(isinstance(p, Person) for p in people)
    assert "Plan: Monthly" in people[0].get_details()
    assert "Specialization: Strength" in people[1].get_details()
    assert [p.role for p in people] == ["member", "trainer"]


@pytest.mark.parametrize("name, phone", [("", "0300-1234567"), ("Ali", "abc"), ("Ali", "12")])
def test_person_validation(name, phone):
    with pytest.raises(ValueError):
        Trainer("T-1", name, phone, "Cardio")


@pytest.mark.parametrize("months, fee", [(0, 100), (1, 0), ("x", 100), (1, -5)])
def test_plan_validation(months, fee):
    with pytest.raises(ValueError):
        MembershipPlan("Bad", months, fee)


def test_add_months_clamps_to_month_end():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert add_months(date(2027, 11, 15), 3) == date(2028, 2, 15)


def test_member_status_and_check_in_rules():
    plan = MembershipPlan("Monthly", 1, 3000, plan_id="P-1")
    member = Member("M-1", "Ali", "0300-1234567", plan, start_date=date(2027, 1, 1))
    assert member.expiry_date == date(2027, 2, 1)
    assert member.status_on(date(2027, 2, 1)) == "active"
    assert member.status_on(date(2027, 2, 2)) == "expired"
    assert not member.can_check_in(date(2027, 2, 2))
    member.deactivate()
    assert member.status_on(date(2027, 1, 10)) == "inactive"


def test_renew_extends_active_membership_from_expiry():
    plan = MembershipPlan("Monthly", 1, 3000, plan_id="P-1")
    member = Member("M-1", "Ali", "0300-1234567", plan, start_date=date(2027, 1, 1))
    member.renew(plan, today=date(2027, 1, 20))
    assert member.expiry_date == date(2027, 3, 1)


def test_renew_expired_membership_starts_today():
    plan = MembershipPlan("Monthly", 1, 3000, plan_id="P-1")
    member = Member("M-1", "Ali", "0300-1234567", plan, start_date=date(2026, 10, 1))
    member.renew(plan, today=date(2027, 1, 20))
    assert member.expiry_date == date(2027, 2, 20)


def test_payment_encapsulation_and_mark_paid():
    payment = Payment("PAY-1", "M-1", 3000, date(2027, 1, 1), "pending")
    with pytest.raises(AttributeError):
        payment.amount = 10
    payment.mark_paid(date(2027, 1, 5))
    assert payment.status == "paid" and payment.paid_on == date(2027, 1, 5)
    with pytest.raises(ValueError):
        payment.mark_paid()


def test_attendance_close():
    record = Attendance("A-1", "M-1", date(2027, 1, 1), time(7, 0))
    with pytest.raises(ValueError):
        record.close(time(6, 0))
    record.close(time(8, 30))
    assert record.duration_minutes == 90
    with pytest.raises(ValueError):
        record.close(time(9, 0))


def test_admin_password_is_hashed():
    admin = Admin("ADM-1", "Boss", "0300-0000000", "Boss", hash_password("secret12"))
    assert admin.username == "boss"
    assert "secret12" not in admin.password_hash
    assert admin.check_password("secret12")
    assert not admin.check_password("wrong")
    with pytest.raises(ValueError):
        hash_password("1234567")


def test_admin_username_is_validated():
    with pytest.raises(ValueError):
        Admin("ADM-1", "Boss", "0300-0000000", "a b", hash_password("secret12"))
