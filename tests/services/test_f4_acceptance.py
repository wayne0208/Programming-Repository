"""End-to-end acceptance tests for SPEC F4: activity management and classroom allocation."""

from datetime import date, time

import pytest

from data_manager import activity_manager
from datamodel import Activity, Classroom, Course, NotFoundError, Student, ValidationError, load_seed_data
from services import activity_service, classroom_allocator
from timetable import timetable_builder


def _make_activity(
    activity_id: str,
    name: str,
    act_date: date,
    start_time: time,
    end_time: time,
    *,
    category: str = "講座",
    capacity: int = 30,
    registered: int = 0,
    required_equipment: list[str] | None = None,
    room: str | None = None,
) -> Activity:
    return Activity(
        activity_id=activity_id,
        name=name,
        date=act_date,
        start_time=start_time,
        end_time=end_time,
        category=category,
        capacity=capacity,
        registered=registered,
        required_equipment=required_equipment if required_equipment is not None else [],
        room=room,
    )


def _make_student(
    student_id: str = "S001",
    name: str = "王小明",
    department: str = "資訊工程學系",
    credit_limit: int = 25,
    enrolled_courses: list[str] | None = None,
    enrolled_activities: list[str] | None = None,
) -> Student:
    return Student(
        student_id=student_id,
        name=name,
        department=department,
        credit_limit=credit_limit,
        enrolled_courses=enrolled_courses if enrolled_courses is not None else [],
        enrolled_activities=enrolled_activities if enrolled_activities is not None else [],
    )


def _load_seed_courses_and_classrooms() -> tuple[dict[str, Course], dict[str, Classroom]]:
    seed, _ = load_seed_data()
    return dict(seed.courses), dict(seed.classrooms)


def _build_ten_valid_activities() -> dict[str, Activity]:
    """Create 10 valid non-conflicting activities compatible with seed courses and classrooms."""
    specs = [
        _make_activity(
            "A01",
            "Python 工作坊",
            date(2026, 3, 2),  # Mon (weekday 1)
            time(8, 10),
            time(10, 0),
            category="工作坊",
            capacity=40,
            registered=15,
            required_equipment=["投影機", "電腦"],
            room="06206",
        ),
        _make_activity(
            "A02",
            "人工智慧講座",
            date(2026, 3, 2),  # Mon
            time(10, 10),
            time(12, 0),
            category="講座",
            capacity=40,
            registered=20,
            required_equipment=["投影機", "麥克風"],
            room="06206",
        ),
        _make_activity(
            "A03",
            "社團迎新茶會",
            date(2026, 3, 2),  # Mon
            time(14, 10),
            time(16, 0),
            category="社團",
            capacity=45,
            registered=10,
            required_equipment=["音響", "麥克風"],
            room="00101",
        ),
        _make_activity(
            "A04",
            "職涯分享講座",
            date(2026, 3, 3),  # Tue (weekday 2)
            time(18, 10),
            time(20, 0),
            category="講座",
            capacity=35,
            registered=12,
            required_equipment=["投影機", "麥克風"],
            room="06302",
        ),
        _make_activity(
            "A05",
            "羽球友誼賽",
            date(2026, 3, 4),  # Wed (weekday 3)
            time(18, 10),
            time(20, 0),
            category="體育",
            capacity=50,
            registered=24,
            required_equipment=["體育器材"],
            room="00101",
        ),
        _make_activity(
            "A06",
            "Git 版本控制工作坊",
            date(2026, 3, 5),  # Thu (weekday 4)
            time(18, 10),
            time(20, 0),
            category="工作坊",
            capacity=30,
            registered=10,
            required_equipment=["投影機", "電腦"],
            room="06206",
        ),
        _make_activity(
            "A07",
            "英語會話角",
            date(2026, 3, 6),  # Fri (weekday 5)
            time(18, 10),
            time(20, 0),
            category="社團",
            capacity=25,
            registered=8,
            required_equipment=["白板"],
            room="03303",
        ),
        _make_activity(
            "A08",
            "週末黑客松說明會",
            date(2026, 3, 7),  # Sat (weekday 6)
            time(9, 10),
            time(12, 0),
            category="講座",
            capacity=45,
            registered=30,
            required_equipment=["投影機", "麥克風", "音響"],
            room="06206",
        ),
        _make_activity(
            "A09",
            "系統設計讀書會",
            date(2026, 3, 7),  # Sat
            time(13, 10),
            time(15, 0),
            category="讀書會",
            capacity=30,
            registered=10,
            required_equipment=["投影機", "白板"],
            room="03303",
        ),
        _make_activity(
            "A10",
            "音樂社團成果展",
            date(2026, 3, 8),  # Sun (weekday 7)
            time(14, 10),
            time(17, 0),
            category="社團",
            capacity=50,
            registered=35,
            required_equipment=["音響", "麥克風"],
            room="00101",
        ),
    ]
    activities: dict[str, Activity] = {}
    for act in specs:
        activity_manager.add_activity(activities, act)
    return activities


def test_lifecycle_add_query_update_cancel_with_ten_activities() -> None:
    """Simulate 10+ valid activities covering add, ID/date/name queries, update, and cancel."""
    courses, classrooms = _load_seed_courses_and_classrooms()
    activities = _build_ten_valid_activities()

    assert len(activities) == 10

    # Add an 11th activity via activity_manager
    extra = _make_activity(
        "A11",
        "Python 進階講座",
        date(2026, 3, 8),  # Sun
        time(9, 10),
        time(11, 0),
        category="講座",
        capacity=35,
        registered=5,
        required_equipment=["投影機"],
        room="06302",
    )
    activity_manager.add_activity(activities, extra)
    assert len(activities) == 11

    # Query by ID
    found = activity_manager.find_activity_by_id(activities, "A06")
    assert found.name == "Git 版本控制工作坊"
    assert found.room == "06206"

    # Query by date (preserves insertion order)
    assert activity_manager.find_activities_by_date(activities, date(2026, 3, 2)) == ["A01", "A02", "A03"]
    assert activity_manager.find_activities_by_date(activities, date(2026, 3, 8)) == ["A10", "A11"]

    # Query by name substring (preserves insertion order)
    assert activity_manager.find_activities_by_name(activities, "講座") == ["A02", "A04", "A11"]
    assert activity_manager.find_activities_by_name(activities, "Python") == ["A01", "A11"]

    # Update an existing activity (rename + reallocate to another valid room on Sunday)
    updated_a11 = _make_activity(
        "A11",
        "Python 實戰講座",
        date(2026, 3, 8),
        time(9, 10),
        time(11, 0),
        category="講座",
        capacity=40,
        registered=5,
        required_equipment=["投影機", "麥克風"],
        room="06206",
    )
    activity_service.update_activity(activities, updated_a11, classrooms, courses)
    assert activity_manager.find_activity_by_id(activities, "A11").name == "Python 實戰講座"
    assert activity_manager.find_activity_by_id(activities, "A11").room == "06206"

    # Cancel activity and verify it can no longer be found
    activity_service.cancel_activity(activities, "A11")
    assert len(activities) == 10
    with pytest.raises(NotFoundError):
        activity_manager.find_activity_by_id(activities, "A11")


def test_multi_person_registration_exact_capacity_and_rejection_without_mutation() -> None:
    """Multi-person registration hits exact capacity and rejects over-activity / over-classroom capacity."""
    _, classrooms = _load_seed_courses_and_classrooms()
    activities: dict[str, Activity] = {}

    # Case 1: Activity capacity (20) is smaller than classroom capacity (03303 has 30)
    limited_by_activity = _make_activity(
        "R01",
        "小型讀書會",
        date(2026, 3, 7),
        time(10, 10),
        time(12, 0),
        capacity=20,
        registered=10,
        room="03303",
    )
    # Case 2: Classroom capacity (03303 has 30) is smaller than activity capacity (35)
    limited_by_room = _make_activity(
        "R02",
        "熱門工作坊",
        date(2026, 3, 8),
        time(10, 10),
        time(12, 0),
        capacity=35,
        registered=25,
        room="03303",
    )
    activity_manager.add_activity(activities, limited_by_activity)
    activity_manager.add_activity(activities, limited_by_room)

    # Multi-person registration succeeds and increments registered by count
    activity_service.register_for_activity(activities, "R01", classrooms, count=6)
    assert activities["R01"].registered == 16

    # Reject exceeding activity capacity without mutating registered
    with pytest.raises(ValidationError):
        activity_service.register_for_activity(activities, "R01", classrooms, count=5)
    assert activities["R01"].registered == 16

    # Hit exact activity capacity (16 + 4 == 20)
    activity_service.register_for_activity(activities, "R01", classrooms, count=4)
    assert activities["R01"].registered == 20

    # Any further registration fails cleanly without mutating
    with pytest.raises(ValidationError):
        activity_service.register_for_activity(activities, "R01", classrooms, count=1)
    assert activities["R01"].registered == 20

    # Reject exceeding classroom capacity (25 + 6 == 31 > 30) without mutating registered
    with pytest.raises(ValidationError):
        activity_service.register_for_activity(activities, "R02", classrooms, count=6)
    assert activities["R02"].registered == 25

    # Hit exact classroom capacity (25 + 5 == 30)
    activity_service.register_for_activity(activities, "R02", classrooms, count=5)
    assert activities["R02"].registered == 30

    # Reject further registration when classroom is full
    with pytest.raises(ValidationError):
        activity_service.register_for_activity(activities, "R02", classrooms, count=1)
    assert activities["R02"].registered == 30


def test_cancel_activity_releases_room_and_cleans_student_timetable() -> None:
    """Canceling an activity frees its room for overlapping activities and keeps student timetable valid."""
    courses, classrooms = _load_seed_courses_and_classrooms()
    activities = _build_ten_valid_activities()

    student = _make_student(
        student_id="S100",
        name="林小華",
        enrolled_courses=["CS001"],
        enrolled_activities=["A01", "A02"],
    )
    students = {student.student_id: student}

    # Overlapping activity competing for room 06206 at A01's date/time (Mon 2026-03-02, 08:10-10:00)
    challenger = _make_activity(
        "A99",
        "臨時研討會",
        date(2026, 3, 2),
        time(8, 10),
        time(10, 0),
        capacity=30,
        registered=5,
        required_equipment=["投影機"],
        room=None,
    )
    activity_manager.add_activity(activities, challenger)

    # Before cancellation, 06206 cannot be allocated to A99 due to A01
    with pytest.raises(ValidationError):
        classroom_allocator.allocate_classroom(activities, "A99", "06206", classrooms, courses)
    assert activities["A99"].room is None

    # Cancel A01 and clean student references
    activity_service.cancel_activity(activities, "A01", students=students)
    assert "A01" not in activities
    assert "A01" not in student.enrolled_activities
    assert "A02" in student.enrolled_activities

    # Room 06206 is now released and can be allocated to overlapping A99
    classroom_allocator.allocate_classroom(activities, "A99", "06206", classrooms, courses)
    assert activities["A99"].room == "06206"

    # Rebuilding timetable for the student succeeds without NotFoundError
    timetable = timetable_builder.build_timetable(student, courses, activities)
    assert len(timetable) == 7
    assert all(len(day) == 12 for day in timetable)
    # A02 (Mon 10:10-12:00 -> 1-3, 1-4) is present; canceled A01 is absent
    assert "A02" in timetable[0][2]
    assert all("A01" not in cell for day in timetable for cell in day)


def test_room_conflicts_course_same_date_activity_and_different_date_same_weekday() -> None:
    """Verify conflicts with courses and same-date activities, and no conflict on different dates."""
    courses, _ = _load_seed_courses_and_classrooms()
    activities: dict[str, Activity] = {}

    # Seed course CS004 occupies room 02303 on Monday (weekday 1) slots 1-5, 1-6 (12:10-14:00)
    monday_existing = _make_activity(
        "M01",
        "週一早場活動",
        date(2026, 3, 2),  # Mon (weekday 1)
        time(8, 10),
        time(10, 0),
        capacity=30,
        registered=10,
        room="06206",
    )
    activity_manager.add_activity(activities, monday_existing)

    # 1. Conflict with existing course CS004 in room 02303
    course_conflict_act = _make_activity(
        "C01",
        "撞課活動",
        date(2026, 3, 2),  # Mon
        time(12, 10),
        time(13, 0),  # slot 1-5
        capacity=20,
        registered=5,
        room=None,
    )
    course_conflicts = classroom_allocator.check_room_conflicts(course_conflict_act, "02303", courses, activities)
    assert "CS004" in course_conflicts

    # 2. Conflict with another activity on the same date with overlapping time
    same_date_overlap = _make_activity(
        "C02",
        "同日重疊活動",
        date(2026, 3, 2),  # Mon 2026-03-02
        time(9, 10),
        time(11, 0),  # overlaps M01 (08:10-10:00)
        capacity=20,
        registered=5,
        room=None,
    )
    same_date_conflicts = classroom_allocator.check_room_conflicts(same_date_overlap, "06206", courses, activities)
    assert "M01" in same_date_conflicts

    # 3. NO conflict with another activity on a different date even if weekday is identical
    next_monday_act = _make_activity(
        "C03",
        "下週一活動",
        date(2026, 3, 9),  # Mon 2026-03-09 (same weekday 1, different date)
        time(8, 10),
        time(10, 0),
        capacity=20,
        registered=5,
        room=None,
    )
    assert next_monday_act.date.isoweekday() == monday_existing.date.isoweekday()
    next_monday_conflicts = classroom_allocator.check_room_conflicts(next_monday_act, "06206", courses, activities)
    assert next_monday_conflicts == {}


def test_no_suitable_classroom_returns_empty_and_diagnoses_every_room() -> None:
    """When no room satisfies capacity + equipment + schedule, report unmet conditions for every room."""
    courses, classrooms = _load_seed_courses_and_classrooms()
    activities: dict[str, Activity] = {}

    # Demands capacity 50 (only 00101 has 50), plus equipment "投影機" (00101 lacks it),
    # and overlaps courses in 02303/06302 on Monday 10:10-12:00.
    impossible = _make_activity(
        "X01",
        "超大型多媒體活動",
        date(2026, 3, 2),  # Mon
        time(10, 10),
        time(12, 0),
        capacity=50,
        registered=0,
        required_equipment=["投影機", "麥克風", "音響"],
        room=None,
    )

    suitable = classroom_allocator.find_suitable_classrooms(impossible, classrooms, courses, activities)
    assert suitable == []

    diagnosis = classroom_allocator.diagnose_unmet_conditions(impossible, classrooms, courses, activities)
    assert list(diagnosis.keys()) == list(classrooms.keys())
    for room_id, reasons in diagnosis.items():
        assert len(reasons) >= 1, f"Expected unmet condition reasons for room {room_id}"
