"""Tests for services.conflict_checker."""

from datetime import date, time

import pytest

from datamodel import Activity, NotFoundError, ValidationError
from services import conflict_checker

# --- sort_slots ---


def test_sort_slots_orders_by_day_and_period() -> None:
    """Sort slots ascending by day and PERIODS order."""
    assert conflict_checker.sort_slots(["2-a", "1-3", "2-9"]) == ["1-3", "2-9", "2-a"]


def test_sort_slots_empty_list() -> None:
    """Return an empty list when given an empty list."""
    assert conflict_checker.sort_slots([]) == []


def test_sort_slots_does_not_mutate_input() -> None:
    """Return a new list without modifying the original input list."""
    original = ["2-a", "1-3", "2-9"]
    result = conflict_checker.sort_slots(original)
    assert result == ["1-3", "2-9", "2-a"]
    assert original == ["2-a", "1-3", "2-9"]
    assert result is not original


def test_sort_slots_preserves_duplicates() -> None:
    """Preserve duplicate slots in the sorted output."""
    assert conflict_checker.sort_slots(["1-2", "1-1", "1-2"]) == ["1-1", "1-2", "1-2"]


@pytest.mark.parametrize("bad_input", [None, "1-1", ("1-1",)])
def test_sort_slots_rejects_non_list_input(bad_input: object) -> None:
    """Raise ValidationError when slots is not a list."""
    with pytest.raises(ValidationError):
        conflict_checker.sort_slots(bad_input)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_slot", ["8-1", "1-d", "1_1", "11-1", 123])
def test_sort_slots_rejects_invalid_slot_element(bad_slot: object) -> None:
    """Raise ValidationError when any element has an invalid format or type."""
    with pytest.raises(ValidationError) as exc_info:
        conflict_checker.sort_slots([bad_slot])  # type: ignore[list-item]
    assert len(exc_info.value.errors) == 1
    assert "0" in exc_info.value.errors[0]
    assert repr(bad_slot) in exc_info.value.errors[0]


def test_sort_slots_collects_multiple_errors() -> None:
    """Collect all slot validation errors and raise ValidationError once."""
    with pytest.raises(ValidationError) as exc_info:
        conflict_checker.sort_slots(["8-1", "1-1", "1-d", 123])  # type: ignore[list-item]
    assert len(exc_info.value.errors) >= 2
    assert len(exc_info.value.errors) == 3


# --- find_overlapping_slots ---


def test_find_overlapping_slots_readme_example() -> None:
    """Return overlapping slots from the README example."""
    assert (
        conflict_checker.find_overlapping_slots(
            ["2-8", "2-9", "2-a"],
            ["2-7", "2-8"],
        )
        == ["2-8"]
    )


def test_find_overlapping_slots_no_overlap() -> None:
    """Return an empty list when there are no overlapping slots."""
    assert conflict_checker.find_overlapping_slots(["1-1", "1-2"], ["2-1", "2-2"]) == []
    assert conflict_checker.find_overlapping_slots([], ["1-1"]) == []


def test_find_overlapping_slots_deduplicates_results() -> None:
    """Return each overlapping slot only once even with duplicate inputs."""
    assert (
        conflict_checker.find_overlapping_slots(
            ["1-1", "1-1", "1-2"],
            ["1-1", "1-1"],
        )
        == ["1-1"]
    )


def test_find_overlapping_slots_orders_across_nine_and_a() -> None:
    """Sort overlapping slots by day and PERIODS order across '9' and 'a'."""
    assert (
        conflict_checker.find_overlapping_slots(
            ["2-a", "1-3", "2-9"],
            ["2-9", "2-a", "1-3"],
        )
        == ["1-3", "2-9", "2-a"]
    )


@pytest.mark.parametrize("bad_input", [None, "1-1", ("1-1",)])
def test_find_overlapping_slots_rejects_non_list_inputs(bad_input: object) -> None:
    """Raise ValidationError when slots_a or slots_b is not a list."""
    with pytest.raises(ValidationError):
        conflict_checker.find_overlapping_slots(bad_input, ["1-1"])  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        conflict_checker.find_overlapping_slots(["1-1"], bad_input)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_slot", ["8-1", "1-d", "1_1", "11-1", 123])
def test_find_overlapping_slots_rejects_invalid_slot_elements(bad_slot: object) -> None:
    """Raise ValidationError when either list contains an invalid slot."""
    with pytest.raises(ValidationError):
        conflict_checker.find_overlapping_slots([bad_slot], ["1-1"])  # type: ignore[list-item]
    with pytest.raises(ValidationError):
        conflict_checker.find_overlapping_slots(["1-1"], [bad_slot])  # type: ignore[list-item]


# --- has_slot_conflict ---


def test_has_slot_conflict_returns_true_when_overlapping() -> None:
    """Return True when the two slot lists share at least one slot."""
    assert conflict_checker.has_slot_conflict(["2-8", "2-9"], ["2-7", "2-8"]) is True


def test_has_slot_conflict_returns_false_when_no_overlap() -> None:
    """Return False when there is no overlap, including empty lists."""
    assert conflict_checker.has_slot_conflict(["1-1", "1-2"], ["2-1", "2-2"]) is False
    assert conflict_checker.has_slot_conflict([], ["1-1"]) is False
    assert conflict_checker.has_slot_conflict(["1-1"], []) is False
    assert conflict_checker.has_slot_conflict([], []) is False


@pytest.mark.parametrize("bad_input", [None, "1-1", ("1-1",)])
def test_has_slot_conflict_rejects_non_list_inputs(bad_input: object) -> None:
    """Raise ValidationError when slots_a or slots_b is not a list."""
    with pytest.raises(ValidationError):
        conflict_checker.has_slot_conflict(bad_input, ["1-1"])  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        conflict_checker.has_slot_conflict(["1-1"], bad_input)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_slot", ["8-1", "1-d", "1_1", "11-1", 123])
def test_has_slot_conflict_rejects_invalid_slot_elements(bad_slot: object) -> None:
    """Raise ValidationError when either list contains an invalid slot."""
    with pytest.raises(ValidationError):
        conflict_checker.has_slot_conflict([bad_slot], ["1-1"])  # type: ignore[list-item]
    with pytest.raises(ValidationError):
        conflict_checker.has_slot_conflict(["1-1"], [bad_slot])  # type: ignore[list-item]


# --- find_slot_conflicts ---


def test_find_slot_conflicts_readme_example() -> None:
    """Return conflicting occupants with sorted overlapping slots from README."""
    occupied = {
        "CS001": ["2-8", "2-9", "2-a"],
        "A01": ["2-7"],
    }
    assert conflict_checker.find_slot_conflicts(["2-7", "2-8"], occupied) == {
        "CS001": ["2-8"],
        "A01": ["2-7"],
    }


def test_find_slot_conflicts_scans_all_and_preserves_order() -> None:
    """Scan every occupant without stopping early and preserve insertion order."""
    occupied = {
        "B": ["2-a", "2-9"],
        "A": ["1-1", "1-2"],
        "C": ["3-1", "2-9", "2-a"],
    }
    result = conflict_checker.find_slot_conflicts(["2-a", "2-9"], occupied)
    assert result == {
        "B": ["2-9", "2-a"],
        "C": ["2-9", "2-a"],
    }
    assert list(result.keys()) == ["B", "C"]


def test_find_slot_conflicts_no_conflict_or_empty() -> None:
    """Return an empty dict when there are no conflicts or occupied is empty."""
    assert conflict_checker.find_slot_conflicts(["1-1"], {"CS001": ["2-1"]}) == {}
    assert conflict_checker.find_slot_conflicts(["1-1"], {}) == {}
    assert conflict_checker.find_slot_conflicts([], {"CS001": ["1-1"]}) == {}


def test_find_slot_conflicts_returns_independent_lists() -> None:
    """Mutating lists in the returned dict does not affect occupied."""
    occupied = {"CS001": ["2-8"]}
    result = conflict_checker.find_slot_conflicts(["2-8"], occupied)
    result["CS001"].append("3-1")
    assert occupied == {"CS001": ["2-8"]}


@pytest.mark.parametrize("bad_input", [None, "1-1", ("1-1",)])
def test_find_slot_conflicts_rejects_non_list_target_slots(bad_input: object) -> None:
    """Raise ValidationError when target_slots is not a list."""
    with pytest.raises(ValidationError):
        conflict_checker.find_slot_conflicts(bad_input, {"CS001": ["1-1"]})  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_slot", ["8-1", "1-d", "1_1", "11-1", 123])
def test_find_slot_conflicts_rejects_invalid_target_slot_element(bad_slot: object) -> None:
    """Raise ValidationError when target_slots contains an invalid slot."""
    with pytest.raises(ValidationError):
        conflict_checker.find_slot_conflicts([bad_slot], {"CS001": ["1-1"]})  # type: ignore[list-item]


@pytest.mark.parametrize("bad_occupied", [None, [], "CS001", [("CS001", ["1-1"])]])
def test_find_slot_conflicts_rejects_non_dict_occupied(bad_occupied: object) -> None:
    """Raise ValidationError when occupied is not a dict."""
    with pytest.raises(ValidationError):
        conflict_checker.find_slot_conflicts(["1-1"], bad_occupied)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_slots", [None, "1-1", ("1-1",), ["8-1"], [123]])
def test_find_slot_conflicts_rejects_invalid_occupied_value(bad_slots: object) -> None:
    """Raise ValidationError when any occupied value is not a valid slot list."""
    with pytest.raises(ValidationError):
        conflict_checker.find_slot_conflicts(["1-1"], {"CS001": bad_slots})  # type: ignore[dict-item]


def test_find_slot_conflicts_collects_multiple_errors_across_inputs() -> None:
    """Collect errors from target_slots and all occupied entries before raising."""
    with pytest.raises(ValidationError) as exc_info:
        conflict_checker.find_slot_conflicts(
            ["8-1"],
            {
                "CS001": "1-1",  # type: ignore[dict-item]
                "CS002": ["1-d", "2-1"],
            },
        )
    assert len(exc_info.value.errors) >= 2
    assert len(exc_info.value.errors) == 3

    with pytest.raises(ValidationError) as exc_info_non_dict:
        conflict_checker.find_slot_conflicts(
            ["8-1"],
            "not-a-dict",  # type: ignore[arg-type]
        )
    assert len(exc_info_non_dict.value.errors) >= 2
    assert len(exc_info_non_dict.value.errors) == 2


# --- collect_student_occupancy ---


def _make_activity(**overrides: object) -> Activity:
    """Create a sample Activity with valid defaults, allowing field overrides."""
    defaults: dict[str, object] = {
        "activity_id": "A01",
        "name": "測試活動",
        "date": date(2026, 12, 15),
        "start_time": time(8, 10),
        "end_time": time(10, 0),
        "category": "講座",
        "capacity": 30,
        "registered": 10,
        "required_equipment": [],
        "room": "06206",
    }
    defaults.update(overrides)
    return Activity(**defaults)  # type: ignore[arg-type]


def test_collect_student_occupancy_preserves_order_courses_then_activities(
    make_course_sample,
    make_student_sample,
) -> None:
    """Return courses in enrolled_courses order followed by activities in order."""
    activity_b = _make_activity(activity_id="A02")
    assert activity_b.slots == ["2-1", "2-2"]
    activity_a = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 16),
        start_time=time(10, 10),
        end_time=time(12, 0),
    )

    courses = {
        "CS001": make_course_sample(code="CS001", slots=["1-1", "1-2"]),
        "CS002": make_course_sample(code="CS002", slots=["3-3", "3-4"]),
    }
    activities = {
        "A01": activity_a,
        "A02": activity_b,
    }
    student = make_student_sample(
        enrolled_courses=["CS002", "CS001"],
        enrolled_activities=["A02", "A01"],
    )

    result = conflict_checker.collect_student_occupancy(student, courses, activities)
    assert list(result.keys()) == ["CS002", "CS001", "A02", "A01"]
    assert result == {
        "CS002": ["3-3", "3-4"],
        "CS001": ["1-1", "1-2"],
        "A02": ["2-1", "2-2"],
        "A01": ["3-3", "3-4"],
    }


def test_collect_student_occupancy_empty_enrollments(
    make_student_sample,
) -> None:
    """Return an empty dict when the student has no courses or activities."""
    student = make_student_sample(enrolled_courses=[], enrolled_activities=[])
    assert conflict_checker.collect_student_occupancy(student, {}, {}) == {}


def test_collect_student_occupancy_returns_list_copies(
    make_course_sample,
    make_student_sample,
) -> None:
    """Mutating lists in the returned dict does not mutate course or activity slots."""
    course = make_course_sample(code="CS001", slots=["1-1", "1-2"])
    activity = _make_activity(activity_id="A01")
    student = make_student_sample(
        enrolled_courses=["CS001"],
        enrolled_activities=["A01"],
    )

    result = conflict_checker.collect_student_occupancy(
        student,
        {"CS001": course},
        {"A01": activity},
    )
    result["CS001"].append("5-1")
    result["A01"].append("5-2")

    assert course.slots == ["1-1", "1-2"]
    assert activity.slots == ["2-1", "2-2"]


def test_collect_student_occupancy_with_seed_data(seed_data) -> None:
    """Collect occupancy for a real student from seed_data."""
    student = seed_data.students["1150101"]
    result = conflict_checker.collect_student_occupancy(
        student,
        seed_data.courses,
        seed_data.activities,
    )
    expected_keys = list(student.enrolled_courses) + list(student.enrolled_activities)
    assert list(result.keys()) == expected_keys
    for code in student.enrolled_courses:
        assert result[code] == seed_data.courses[code].slots
    for activity_id in student.enrolled_activities:
        assert result[activity_id] == seed_data.activities[activity_id].slots


def test_collect_student_occupancy_missing_course_raises_not_found(
    make_student_sample,
) -> None:
    """Raise NotFoundError listing a missing course code."""
    student = make_student_sample(
        enrolled_courses=["CS999"],
        enrolled_activities=[],
    )
    with pytest.raises(NotFoundError) as exc_info:
        conflict_checker.collect_student_occupancy(student, {}, {})
    assert "CS999" in str(exc_info.value)


def test_collect_student_occupancy_missing_activity_raises_not_found(
    make_course_sample,
    make_student_sample,
) -> None:
    """Raise NotFoundError listing a missing activity ID."""
    student = make_student_sample(
        enrolled_courses=["CS001"],
        enrolled_activities=["A999"],
    )
    courses = {"CS001": make_course_sample(code="CS001")}
    with pytest.raises(NotFoundError) as exc_info:
        conflict_checker.collect_student_occupancy(student, courses, {})
    assert "A999" in str(exc_info.value)


def test_collect_student_occupancy_collects_all_missing_ids(
    make_course_sample,
    make_student_sample,
) -> None:
    """Collect all missing course and activity IDs into one NotFoundError."""
    student = make_student_sample(
        enrolled_courses=["CS001", "CS404", "CS405"],
        enrolled_activities=["A01", "A404", "A405"],
    )
    courses = {"CS001": make_course_sample(code="CS001")}
    activities = {"A01": _make_activity(activity_id="A01")}

    with pytest.raises(NotFoundError) as exc_info:
        conflict_checker.collect_student_occupancy(student, courses, activities)

    message = str(exc_info.value)
    for missing_id in ("CS404", "CS405", "A404", "A405"):
        assert missing_id in message


# --- collect_room_occupancy ---


def test_collect_room_occupancy_filters_and_preserves_order(
    make_course_sample,
) -> None:
    """Collect matching courses then activities in dict insertion order."""
    courses = {
        "CS002": make_course_sample(code="CS002", room="06206", slots=["2-1", "2-2"]),
        "CS999": make_course_sample(code="CS999", room="03303", slots=["1-1"]),
        "CS001": make_course_sample(code="CS001", room="06206", slots=["1-1", "1-2"]),
    }
    activities = {
        "A02": _make_activity(
            activity_id="A02",
            room="06206",
            date=date(2026, 12, 16),
            start_time=time(10, 10),
            end_time=time(12, 0),
        ),
        "A03": _make_activity(activity_id="A03", room=None),
        "A04": _make_activity(activity_id="A04", room="03303"),
        "A01": _make_activity(activity_id="A01", room="06206"),
    }

    result = conflict_checker.collect_room_occupancy("06206", courses, activities)
    assert list(result.keys()) == ["CS002", "CS001", "A02", "A01"]
    assert result == {
        "CS002": ["2-1", "2-2"],
        "CS001": ["1-1", "1-2"],
        "A02": ["3-3", "3-4"],
        "A01": ["2-1", "2-2"],
    }


def test_collect_room_occupancy_excludes_specified_ids(
    make_course_sample,
) -> None:
    """Exclude courses and activities whose IDs are in exclude_ids."""
    courses = {
        "CS001": make_course_sample(code="CS001", room="06206", slots=["1-1", "1-2"]),
        "CS002": make_course_sample(code="CS002", room="06206", slots=["2-1", "2-2"]),
    }
    activities = {
        "A01": _make_activity(activity_id="A01", room="06206"),
        "A02": _make_activity(
            activity_id="A02",
            room="06206",
            date=date(2026, 12, 16),
            start_time=time(10, 10),
            end_time=time(12, 0),
        ),
    }

    result_default = conflict_checker.collect_room_occupancy(
        "06206", courses, activities, exclude_ids=None
    )
    assert list(result_default.keys()) == ["CS001", "CS002", "A01", "A02"]

    result_excluded = conflict_checker.collect_room_occupancy(
        "06206",
        courses,
        activities,
        exclude_ids={"CS001", "A02"},
    )
    assert list(result_excluded.keys()) == ["CS002", "A01"]
    assert result_excluded == {
        "CS002": ["2-1", "2-2"],
        "A01": ["2-1", "2-2"],
    }


@pytest.mark.parametrize("bad_room", ["", "   ", None, 123])
def test_collect_room_occupancy_rejects_invalid_room(bad_room: object) -> None:
    """Raise ValidationError when room is not a non-empty string."""
    with pytest.raises(ValidationError):
        conflict_checker.collect_room_occupancy(bad_room, {}, {})  # type: ignore[arg-type]


def test_collect_room_occupancy_returns_list_copies(
    make_course_sample,
) -> None:
    """Mutating lists in the returned dict does not mutate course or activity slots."""
    course = make_course_sample(code="CS001", room="06206", slots=["1-1", "1-2"])
    activity = _make_activity(activity_id="A01", room="06206")

    result = conflict_checker.collect_room_occupancy(
        "06206",
        {"CS001": course},
        {"A01": activity},
    )
    result["CS001"].append("5-1")
    result["A01"].append("5-2")

    assert course.slots == ["1-1", "1-2"]
    assert activity.slots == ["2-1", "2-2"]


def test_collect_room_occupancy_returns_empty_when_no_match(
    make_course_sample,
) -> None:
    """Return an empty dict when no course or activity matches the room."""
    courses = {"CS001": make_course_sample(code="CS001", room="03303")}
    activities = {"A01": _make_activity(activity_id="A01", room="03303")}

    assert conflict_checker.collect_room_occupancy("06206", courses, activities) == {}
    assert conflict_checker.collect_room_occupancy("06206", {}, {}) == {}


def test_collect_room_occupancy_with_seed_data(seed_data) -> None:
    """Smoke test collect_room_occupancy with seed_data for room 06206."""
    result = conflict_checker.collect_room_occupancy(
        "06206",
        seed_data.courses,
        seed_data.activities,
    )
    assert "CS001" in result


# --- activities_overlap ---


def test_activities_overlap_same_day_partial_overlap() -> None:
    """Return True when two activities on the same day partially overlap."""
    a = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 15),
        start_time=time(8, 0),
        end_time=time(10, 0),
    )
    b = _make_activity(
        activity_id="A02",
        date=date(2026, 12, 15),
        start_time=time(9, 0),
        end_time=time(11, 0),
    )
    assert conflict_checker.activities_overlap(a, b) is True


def test_activities_overlap_different_dates_returns_false() -> None:
    """Return False when activities are on different dates even with overlapping times."""
    a = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 15),
        start_time=time(8, 0),
        end_time=time(10, 0),
    )
    b = _make_activity(
        activity_id="A02",
        date=date(2026, 12, 16),
        start_time=time(9, 0),
        end_time=time(11, 0),
    )
    assert conflict_checker.activities_overlap(a, b) is False


def test_activities_overlap_adjacent_endpoints_returns_false() -> None:
    """Return False when one activity ends exactly when the other starts."""
    a = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 15),
        start_time=time(8, 0),
        end_time=time(9, 0),
    )
    b = _make_activity(
        activity_id="A02",
        date=date(2026, 12, 15),
        start_time=time(9, 0),
        end_time=time(10, 0),
    )
    assert conflict_checker.activities_overlap(a, b) is False


def test_activities_overlap_contained_interval_returns_true() -> None:
    """Return True when one activity completely contains the other."""
    outer = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 15),
        start_time=time(8, 0),
        end_time=time(12, 0),
    )
    inner = _make_activity(
        activity_id="A02",
        date=date(2026, 12, 15),
        start_time=time(9, 0),
        end_time=time(10, 0),
    )
    assert conflict_checker.activities_overlap(outer, inner) is True


def test_activities_overlap_is_symmetric() -> None:
    """Return the same result regardless of argument order."""
    morning = _make_activity(
        activity_id="A01",
        date=date(2026, 12, 15),
        start_time=time(8, 0),
        end_time=time(10, 0),
    )
    overlapping = _make_activity(
        activity_id="A02",
        date=date(2026, 12, 15),
        start_time=time(9, 0),
        end_time=time(11, 0),
    )
    adjacent = _make_activity(
        activity_id="A03",
        date=date(2026, 12, 15),
        start_time=time(10, 0),
        end_time=time(11, 0),
    )
    other_day = _make_activity(
        activity_id="A04",
        date=date(2026, 12, 16),
        start_time=time(8, 0),
        end_time=time(10, 0),
    )

    assert conflict_checker.activities_overlap(morning, overlapping) == (
        conflict_checker.activities_overlap(overlapping, morning)
    )
    assert conflict_checker.activities_overlap(morning, adjacent) == (
        conflict_checker.activities_overlap(adjacent, morning)
    )
    assert conflict_checker.activities_overlap(morning, other_day) == (
        conflict_checker.activities_overlap(other_day, morning)
    )
