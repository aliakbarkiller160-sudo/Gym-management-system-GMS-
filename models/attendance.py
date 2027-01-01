from datetime import datetime


class Attendance:
    def __init__(self, attendance_id, member_id, day, check_in, check_out=None):
        self._attendance_id = attendance_id
        self._member_id = member_id
        self._day = day
        self._check_in = check_in
        self._check_out = check_out

    @property
    def attendance_id(self):
        return self._attendance_id

    @property
    def member_id(self):
        return self._member_id

    @property
    def day(self):
        return self._day

    @property
    def check_in(self):
        return self._check_in

    @property
    def check_out(self):
        return self._check_out

    @property
    def is_open(self):
        return self._check_out is None

    def close(self, when):
        if not self.is_open:
            raise ValueError("Member has already checked out.")
        if when < self._check_in:
            raise ValueError("Check-out time cannot be before check-in time.")
        self._check_out = when

    @property
    def duration_minutes(self):
        if self.is_open:
            return None
        start = datetime.combine(self._day, self._check_in)
        end = datetime.combine(self._day, self._check_out)
        return int((end - start).total_seconds() // 60)

    def to_dict(self):
        return {
            "id": self._attendance_id,
            "member_id": self._member_id,
            "date": self._day.isoformat(),
            "check_in": self._check_in.strftime("%H:%M"),
            "check_out": self._check_out.strftime("%H:%M") if self._check_out else None,
        }
