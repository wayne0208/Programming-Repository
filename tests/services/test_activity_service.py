"""Unit tests for services.activity_service."""

from datetime import date, time

import pytest

from datamodel import Activity, Classroom, Course, NotFoundError, Student, ValidationError
from services import activity_service


def _make_course(
    code: str = "CS001",
    room: str = "R101",
    slots: list[str] | None = None,
) -> Course:
    return Course(
        code=code,
        name=f"Course {code}",
        credits=3,
        category="必修",
        teacher="Prof. Lin",
        capacity=60,
        enrolled=30,
        room=room,
        slots=slots if slots is not None else ["1-1", "1-2"],
    )


def _make_classroom(
    room_id: str = "R101",
    capacity: int = 50,
    equipment: list[str] | None = None,
) -> Classroom:
    return Classroom(
        room_id=room_id,
        capacity=capacity,
        equipment=equipment if equipment is not None else ["投影機", "麥克風"],
    )


def _make_activity(
    activity_id: str = "A01",
    act_date: date = date(2026, 3, 2),  # Monday (weekday 1)
    start_time: time = time(8, 10),
    end_time: time = time(10, 0),
    capacity: int = 30,
    registered: int = 10,
    required_equipment: list[str] | None = None,
    room: str | None = None,
) -> Activity:
    return Activity(
        activity_id=activity_id,
        name=f"Activity {activity_id}",
        date=act_date,
        start_time=start_time,
        end_time=end_time,
        category="講座",
        capacity=capacity,
        registered=registered,
        required_equipment=required_equipment if required_equipment is not None else [],
        room=room,
    )


def _make_student(
    student_id: str = "S001",
    enrolled_activities: list[str] | None = None,
) -> Student:
    return Student(
        student_id=student_id,
        name=f"Student {student_id}",
        department="CSIE",
        credit_limit=25,
        enrolled_courses=[],
        enrolled_activities=enrolled_activities if enrolled_activities is not None else [],
    )


class TestUpdateActivity:
    """Tests for update_activity."""

    def test_valid_update_replaces_activity_in_place(self) -> None:
        original = _make_activity(activity_id="A01", capacity=30, registered=10, room="R101")
        activities = {"A01": original}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50, equipment=["投影機"])}
        courses = {"CS001": _make_course(room="R101", slots=["1-5", "1-6"])}

        updated = _make_activity(
            activity_id="A01",
            capacity=40,
            registered=15,
            required_equipment=["投影機"],
            room="R101",
        )
        activity_service.update_activity(activities, updated, classrooms, courses)

        assert activities["A01"] is updated

    def test_time_conflict_rejected_atomically(self) -> None:
        original = _make_activity(
            activity_id="A01",
            start_time=time(10, 10),
            end_time=time(12, 0),
            room="R101",
        )
        activities = {"A01": original}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50)}
        courses = {"CS001": _make_course(room="R101", slots=["1-1", "1-2"])}

        conflicting = _make_activity(
            activity_id="A01",
            start_time=time(8, 10),
            end_time=time(10, 0),
            room="R101",
        )
        with pytest.raises(ValidationError):
            activity_service.update_activity(activities, conflicting, classrooms, courses)

        assert activities["A01"] is original

    def test_registered_exceeds_capacity_rejected_atomically(self) -> None:
        original = _make_activity(activity_id="A01", capacity=30, registered=10, room=None)
        activities = {"A01": original}
        updated = _make_activity(activity_id="A01", capacity=20, registered=25, room=None)

        with pytest.raises(ValidationError) as exc_info:
            activity_service.update_activity(activities, updated, {}, {})

        assert activities["A01"] is original
        assert exc_info.value.errors

    def test_missing_equipment_rejected_atomically(self) -> None:
        original = _make_activity(activity_id="A01", room="R101")
        activities = {"A01": original}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50, equipment=["投影機"])}
        updated = _make_activity(activity_id="A01", required_equipment=["音響"], room="R101")

        with pytest.raises(ValidationError) as exc_info:
            activity_service.update_activity(activities, updated, classrooms, {})

        assert activities["A01"] is original
        assert any("音響" in err for err in exc_info.value.errors)

    def test_multiple_errors_collected_together(self) -> None:
        original = _make_activity(activity_id="A01", room="R101")
        activities = {"A01": original}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=20, equipment=["投影機"])}
        courses = {"CS001": _make_course(room="R101", slots=["1-1", "1-2"])}
        updated = _make_activity(
            activity_id="A01",
            start_time=time(8, 10),
            end_time=time(10, 0),
            capacity=30,
            registered=35,
            required_equipment=["音響"],
            room="R101",
        )

        with pytest.raises(ValidationError) as exc_info:
            activity_service.update_activity(activities, updated, classrooms, courses)

        assert activities["A01"] is original
        assert len(exc_info.value.errors) >= 4

    def test_changing_room_to_valid_room_succeeds(self) -> None:
        original = _make_activity(activity_id="A01", capacity=30, registered=10, room="R101")
        activities = {"A01": original}
        classrooms = {
            "R101": _make_classroom(room_id="R101", capacity=50),
            "R102": _make_classroom(room_id="R102", capacity=40, equipment=["投影機"]),
        }
        updated = _make_activity(
            activity_id="A01",
            capacity=30,
            registered=10,
            required_equipment=["投影機"],
            room="R102",
        )

        activity_service.update_activity(activities, updated, classrooms, {})

        assert activities["A01"] is updated
        assert activities["A01"].room == "R102"

    def test_setting_room_to_none_succeeds_when_registered_within_capacity(self) -> None:
        original = _make_activity(activity_id="A01", capacity=30, registered=10, room="R101")
        activities = {"A01": original}
        updated = _make_activity(activity_id="A01", capacity=30, registered=30, room=None)

        activity_service.update_activity(activities, updated, {}, {})

        assert activities["A01"] is updated
        assert activities["A01"].room is None

    def test_missing_activity_raises_not_found(self) -> None:
        activities: dict[str, Activity] = {}
        updated = _make_activity(activity_id="MISSING", room=None)

        with pytest.raises(NotFoundError):
            activity_service.update_activity(activities, updated, {}, {})

        assert activities == {}

    def test_missing_room_raises_not_found(self) -> None:
        original = _make_activity(activity_id="A01", room=None)
        activities = {"A01": original}
        updated = _make_activity(activity_id="A01", room="NO_ROOM")

        with pytest.raises(NotFoundError):
            activity_service.update_activity(activities, updated, {}, {})

        assert activities["A01"] is original


class TestRegisterForActivity:
    """Tests for register_for_activity."""

    def test_single_registration_default_count(self) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50)}

        activity_service.register_for_activity(activities, "A01", classrooms)

        assert act.registered == 11

    def test_multi_person_registration_succeeds(self) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50)}

        activity_service.register_for_activity(activities, "A01", classrooms, count=5)

        assert act.registered == 15

    def test_hitting_exact_capacity_succeeds(self) -> None:
        act = _make_activity(activity_id="A01", capacity=20, registered=15, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=20)}

        activity_service.register_for_activity(activities, "A01", classrooms, count=5)

        assert act.registered == 20

    def test_exceeding_activity_capacity_rejected_atomically(self) -> None:
        act = _make_activity(activity_id="A01", capacity=20, registered=18, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50)}

        with pytest.raises(ValidationError) as exc_info:
            activity_service.register_for_activity(activities, "A01", classrooms, count=3)

        assert act.registered == 18
        assert len(exc_info.value.errors) == 1

    def test_exceeding_classroom_capacity_rejected_atomically(self) -> None:
        act = _make_activity(activity_id="A01", capacity=50, registered=18, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=20)}

        with pytest.raises(ValidationError) as exc_info:
            activity_service.register_for_activity(activities, "A01", classrooms, count=3)

        assert act.registered == 18
        assert len(exc_info.value.errors) == 1

    def test_exceeding_both_limits_collected_in_one_error(self) -> None:
        act = _make_activity(activity_id="A01", capacity=20, registered=18, room="R101")
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=19)}

        with pytest.raises(ValidationError) as exc_info:
            activity_service.register_for_activity(activities, "A01", classrooms, count=3)

        assert act.registered == 18
        assert len(exc_info.value.errors) == 2

    @pytest.mark.parametrize("bad_count", [0, -1, True, False, 1.5, "2", None])
    def test_invalid_count_rejected(self, bad_count: object) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, room=None)
        activities = {"A01": act}

        with pytest.raises(ValidationError):
            activity_service.register_for_activity(activities, "A01", {}, count=bad_count)  # type: ignore[arg-type]

        assert act.registered == 10

    def test_missing_activity_raises_not_found(self) -> None:
        with pytest.raises(NotFoundError):
            activity_service.register_for_activity({}, "MISSING", {})

    def test_missing_assigned_room_raises_not_found(self) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, room="R999")
        activities = {"A01": act}

        with pytest.raises(NotFoundError):
            activity_service.register_for_activity(activities, "A01", {})

        assert act.registered == 10

    def test_classrooms_argument_is_required(self) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, room=None)
        activities = {"A01": act}

        with pytest.raises(TypeError):
            activity_service.register_for_activity(activities, "A01")  # type: ignore[call-arg]

    def test_unassigned_activity_checks_only_activity_capacity(self) -> None:
        act = _make_activity(activity_id="A01", capacity=25, registered=20, room=None)
        activities = {"A01": act}

        activity_service.register_for_activity(activities, "A01", {}, count=5)
        assert act.registered == 25

        with pytest.raises(ValidationError) as exc_info:
            activity_service.register_for_activity(activities, "A01", {}, count=1)

        assert act.registered == 25
        assert len(exc_info.value.errors) == 1


class TestCancelActivity:
    """Tests for cancel_activity."""

    def test_cancel_without_students_removes_activity(self) -> None:
        activities = {"A01": _make_activity(activity_id="A01"), "A02": _make_activity(activity_id="A02")}

        activity_service.cancel_activity(activities, "A01")

        assert "A01" not in activities
        assert "A02" in activities

    def test_cancel_with_students_cleans_enrolled_activities(self) -> None:
        activities = {"A01": _make_activity(activity_id="A01"), "A02": _make_activity(activity_id="A02")}
        students = {
            "S001": _make_student(student_id="S001", enrolled_activities=["A01", "A02"]),
            "S002": _make_student(student_id="S002", enrolled_activities=["A01"]),
            "S003": _make_student(student_id="S003", enrolled_activities=["A02"]),
        }

        activity_service.cancel_activity(activities, "A01", students=students)

        assert "A01" not in activities
        assert "A02" in activities
        assert students["S001"].enrolled_activities == ["A02"]
        assert students["S002"].enrolled_activities == []
        assert students["S003"].enrolled_activities == ["A02"]

    def test_cancel_nonexistent_activity_raises_not_found_without_mutating(self) -> None:
        act = _make_activity(activity_id="A02")
        activities = {"A02": act}
        students = {"S001": _make_student(student_id="S001", enrolled_activities=["A01", "A02"])}

        with pytest.raises(NotFoundError):
            activity_service.cancel_activity(activities, "A01", students=students)

        assert activities == {"A02": act}
        assert students["S001"].enrolled_activities == ["A01", "A02"]
