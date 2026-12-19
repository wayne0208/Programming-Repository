"""Unit tests for services.classroom_allocator."""

from datetime import date, time

import pytest

from datamodel import Activity, Classroom, Course, NotFoundError, ValidationError
from services import classroom_allocator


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


class TestCheckRoomConflicts:
    """Tests for check_room_conflicts."""

    def test_no_conflicts_returns_empty_dict(self) -> None:
        act = _make_activity(start_time=time(10, 10), end_time=time(11, 0))
        courses = {"CS001": _make_course(slots=["1-1"])}
        result = classroom_allocator.check_room_conflicts(act, "R101", courses, {})
        assert result == {}

    def test_detects_course_conflict_and_activity_conflict_in_order(self) -> None:
        act = _make_activity(
            activity_id="A01",
            start_time=time(8, 10),
            end_time=time(10, 0),  # 1-1, 1-2
        )
        courses = {
            "CS001": _make_course(code="CS001", room="R101", slots=["1-2"]),
            "CS002": _make_course(code="CS002", room="R102", slots=["1-1"]),
        }
        other = _make_activity(
            activity_id="A02",
            act_date=date(2026, 3, 2),
            start_time=time(8, 30),
            end_time=time(9, 30),  # overlaps 1-1, 1-2
            room="R101",
        )
        activities = {"A01": act, "A02": other}

        conflicts = classroom_allocator.check_room_conflicts(act, "R101", courses, activities)
        assert list(conflicts.keys()) == ["CS001", "A02"]
        assert conflicts == {"CS001": ["1-2"], "A02": ["1-1", "1-2"]}

    def test_break_time_activity_overlap_keeps_key_with_empty_slots(self) -> None:
        act = _make_activity(
            activity_id="A01",
            act_date=date(2026, 3, 2),
            start_time=time(9, 0),
            end_time=time(9, 10),
        )
        other = _make_activity(
            activity_id="A02",
            act_date=date(2026, 3, 2),
            start_time=time(9, 2),
            end_time=time(9, 8),
            room="R101",
        )
        assert act.slots == []
        assert other.slots == []

        conflicts = classroom_allocator.check_room_conflicts(act, "R101", {}, {"A01": act, "A02": other})
        assert conflicts == {"A02": []}

    def test_different_date_same_weekday_has_no_activity_conflict(self) -> None:
        act = _make_activity(
            activity_id="A01",
            act_date=date(2026, 3, 2),  # Monday
            start_time=time(8, 10),
            end_time=time(10, 0),
        )
        other = _make_activity(
            activity_id="A02",
            act_date=date(2026, 3, 9),  # Next Monday
            start_time=time(8, 10),
            end_time=time(10, 0),
            room="R101",
        )
        conflicts = classroom_allocator.check_room_conflicts(act, "R101", {}, {"A01": act, "A02": other})
        assert conflicts == {}

    def test_excludes_self_and_exclude_ids(self) -> None:
        act = _make_activity(
            activity_id="A01",
            start_time=time(8, 10),
            end_time=time(10, 0),
            room="R101",
        )
        courses = {"CS001": _make_course(code="CS001", room="R101", slots=["1-1"])}
        other = _make_activity(
            activity_id="A02",
            start_time=time(8, 10),
            end_time=time(9, 0),
            room="R101",
        )
        activities = {"A01": act, "A02": other}

        conflicts = classroom_allocator.check_room_conflicts(
            act, "R101", courses, activities, exclude_ids={"CS001", "A02"}
        )
        assert conflicts == {}

    def test_invalid_room_id_and_exclude_ids_collect_errors(self) -> None:
        act = _make_activity()
        with pytest.raises(ValidationError) as exc_info:
            classroom_allocator.check_room_conflicts(
                act,
                "   ",
                {},
                {},
                exclude_ids=["CS001"],  # type: ignore[arg-type]
            )
        msg = str(exc_info.value)
        assert "room_id" in msg
        assert "exclude_ids" in msg

    def test_invalid_room_id_type_raises_validation_error(self) -> None:
        act = _make_activity()
        with pytest.raises(ValidationError):
            classroom_allocator.check_room_conflicts(act, 123, {}, {})  # type: ignore[arg-type]

    def test_invalid_exclude_ids_type_raises_validation_error(self) -> None:
        act = _make_activity()
        with pytest.raises(ValidationError):
            classroom_allocator.check_room_conflicts(act, "R101", {}, {}, exclude_ids="A01")  # type: ignore[arg-type]


class TestEvaluateClassroom:
    """Tests for evaluate_classroom."""

    def test_suitable_classroom_returns_empty_list(self) -> None:
        act = _make_activity(capacity=30, registered=10, required_equipment=["投影機"])
        room = _make_classroom(room_id="R101", capacity=50, equipment=["投影機", "麥克風"])
        assert classroom_allocator.evaluate_classroom(act, room, {}, {}) == []

    def test_collects_capacity_equipment_and_conflict_reasons_together(self) -> None:
        act = _make_activity(
            activity_id="A01",
            start_time=time(8, 10),
            end_time=time(10, 0),
            capacity=30,
            registered=45,  # required_seats = max(30, 45) = 45
            required_equipment=["投影機", "白板", "視訊設備"],
        )
        room = _make_classroom(room_id="R101", capacity=40, equipment=["投影機"])
        courses = {"CS001": _make_course(code="CS001", room="R101", slots=["1-1"])}
        other = _make_activity(
            activity_id="A02",
            start_time=time(9, 10),
            end_time=time(10, 0),
            room="R101",
        )

        reasons = classroom_allocator.evaluate_classroom(act, room, courses, {"A01": act, "A02": other})
        assert len(reasons) == 3
        assert "45" in reasons[0] and "40" in reasons[0]
        assert "白板" in reasons[1] and "視訊設備" in reasons[1]
        assert "CS001" in reasons[2] and "1-1" in reasons[2]
        assert "A02" in reasons[2] and "1-2" in reasons[2]

    def test_break_time_conflict_reason_mentions_time_overlap(self) -> None:
        act = _make_activity(activity_id="A01", start_time=time(9, 0), end_time=time(9, 10))
        other = _make_activity(activity_id="A02", start_time=time(9, 2), end_time=time(9, 8), room="R101")
        room = _make_classroom(room_id="R101", capacity=50, equipment=[])

        reasons = classroom_allocator.evaluate_classroom(act, room, {}, {"A01": act, "A02": other})
        assert len(reasons) == 1
        assert "A02" in reasons[0]

    def test_respects_exclude_ids(self) -> None:
        act = _make_activity(activity_id="A01", start_time=time(8, 10), end_time=time(9, 0))
        room = _make_classroom(room_id="R101", capacity=50, equipment=[])
        courses = {"CS001": _make_course(code="CS001", room="R101", slots=["1-1"])}

        reasons = classroom_allocator.evaluate_classroom(act, room, courses, {}, exclude_ids={"CS001"})
        assert reasons == []

    def test_invalid_exclude_ids_raises_validation_error(self) -> None:
        act = _make_activity()
        room = _make_classroom()
        with pytest.raises(ValidationError):
            classroom_allocator.evaluate_classroom(act, room, {}, {}, exclude_ids=["CS001"])  # type: ignore[arg-type]


class TestFindSuitableClassrooms:
    """Tests for find_suitable_classrooms."""

    def test_preserves_insertion_order_and_excludes_unsuitable(self) -> None:
        act = _make_activity(capacity=30, registered=10, required_equipment=["投影機"])
        classrooms = {
            "R301": _make_classroom(room_id="R301", capacity=50, equipment=["投影機"]),
            "R101": _make_classroom(room_id="R101", capacity=20, equipment=["投影機"]),
            "R201": _make_classroom(room_id="R201", capacity=30, equipment=["投影機", "麥克風"]),
        }
        courses = {"CS001": _make_course(code="CS001", room="R201", slots=["1-3"])}

        result = classroom_allocator.find_suitable_classrooms(act, classrooms, courses, {})
        assert result == ["R301", "R201"]

    def test_returns_empty_list_when_none_suitable(self) -> None:
        act = _make_activity(capacity=100, registered=10)
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50)}
        assert classroom_allocator.find_suitable_classrooms(act, classrooms, {}, {}) == []

    def test_invalid_exclude_ids_raises_validation_error(self) -> None:
        act = _make_activity()
        with pytest.raises(ValidationError):
            classroom_allocator.find_suitable_classrooms(act, {}, {}, {}, exclude_ids="bad")  # type: ignore[arg-type]


class TestDiagnoseUnmetConditions:
    """Tests for diagnose_unmet_conditions."""

    def test_returns_only_unsuitable_rooms_in_insertion_order(self) -> None:
        act = _make_activity(capacity=30, registered=10, required_equipment=["投影機"])
        classrooms = {
            "R301": _make_classroom(room_id="R301", capacity=50, equipment=["投影機"]),
            "R101": _make_classroom(room_id="R101", capacity=20, equipment=["投影機"]),
            "R201": _make_classroom(room_id="R201", capacity=50, equipment=[]),
        }

        unmet = classroom_allocator.diagnose_unmet_conditions(act, classrooms, {}, {})
        assert list(unmet.keys()) == ["R101", "R201"]
        assert "30" in unmet["R101"][0]
        assert "投影機" in unmet["R201"][0]

    def test_returns_empty_dict_when_all_suitable(self) -> None:
        act = _make_activity(capacity=20, registered=5, required_equipment=["投影機"])
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=30, equipment=["投影機"])}
        assert classroom_allocator.diagnose_unmet_conditions(act, classrooms, {}, {}) == {}

    def test_invalid_exclude_ids_raises_validation_error(self) -> None:
        act = _make_activity()
        with pytest.raises(ValidationError):
            classroom_allocator.diagnose_unmet_conditions(act, {}, {}, {}, exclude_ids="bad")  # type: ignore[arg-type]


class TestAllocateClassroom:
    """Tests for allocate_classroom."""

    def test_allocates_room_when_all_conditions_met(self) -> None:
        act = _make_activity(activity_id="A01", capacity=30, registered=10, required_equipment=["投影機"], room=None)
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=50, equipment=["投影機", "麥克風"])}

        classroom_allocator.allocate_classroom(activities, "A01", "R101", classrooms, {})
        assert activities["A01"].room == "R101"

    def test_raises_not_found_for_missing_activity(self) -> None:
        classrooms = {"R101": _make_classroom(room_id="R101")}
        with pytest.raises(NotFoundError):
            classroom_allocator.allocate_classroom({}, "MISSING", "R101", classrooms, {})

    def test_raises_not_found_for_missing_classroom_without_mutation(self) -> None:
        act = _make_activity(activity_id="A01", room="R202")
        activities = {"A01": act}
        with pytest.raises(NotFoundError):
            classroom_allocator.allocate_classroom(activities, "A01", "MISSING", {}, {})
        assert activities["A01"].room == "R202"

    def test_raises_validation_error_atomically_without_mutation(self) -> None:
        act = _make_activity(
            activity_id="A01",
            capacity=40,
            registered=10,
            required_equipment=["白板"],
            room="R202",
        )
        activities = {"A01": act}
        classrooms = {"R101": _make_classroom(room_id="R101", capacity=20, equipment=[])}

        with pytest.raises(ValidationError) as exc_info:
            classroom_allocator.allocate_classroom(activities, "A01", "R101", classrooms, {})

        msg = str(exc_info.value)
        assert "40" in msg
        assert "白板" in msg
        assert activities["A01"].room == "R202"
