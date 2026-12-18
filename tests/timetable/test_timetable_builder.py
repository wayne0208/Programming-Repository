"""Tests for timetable.timetable_builder."""

from __future__ import annotations

import copy
from datetime import date, time

import pytest

from datamodel import Activity, Course, NotFoundError, Student, ValidationError
from timetable import timetable_builder
from timetable._validation import DAY_COUNT, PERIOD_COUNT


def test_build_timetable_from_occupancy_empty_returns_7x12_empty_matrix() -> None:
    """Empty occupancy dict returns a fresh 7x12 matrix of empty lists."""
    result = timetable_builder.build_timetable_from_occupancy({})
    assert len(result) == DAY_COUNT
    assert all(len(row) == PERIOD_COUNT for row in result)
    assert all(cell == [] for row in result for cell in row)

    # Cells must not alias each other
    result[0][0].append("X")
    assert result[0][1] == []
    assert result[1][0] == []


def test_build_timetable_from_occupancy_multi_slot_and_overlap_order() -> None:
    """Multi-slot occupants populate every slot and overlaps preserve insertion order."""
    occupied = {
        "CS001": ["2-8", "2-9", "4-3"],
        "A01": ["2-7", "2-8"],
    }
    snapshot = copy.deepcopy(occupied)

    result = timetable_builder.build_timetable_from_occupancy(occupied)

    assert result[1][6] == ["A01"]
    assert result[1][7] == ["CS001", "A01"]
    assert result[1][8] == ["CS001"]
    assert result[3][2] == ["CS001"]
    assert occupied == snapshot


def test_build_timetable_from_occupancy_deduplicates_same_occupant_in_cell() -> None:
    """Duplicate slot entries for the same occupant do not duplicate IDs in a cell."""
    result = timetable_builder.build_timetable_from_occupancy({"CS001": ["1-1", "1-1"]})
    assert result[0][0] == ["CS001"]


@pytest.mark.parametrize("bad_occupied", [None, [], "not-a-dict", 123])
def test_build_timetable_from_occupancy_rejects_non_dict(bad_occupied: object) -> None:
    """Non-dict occupied input raises ValidationError."""
    with pytest.raises(ValidationError):
        timetable_builder.build_timetable_from_occupancy(bad_occupied)  # type: ignore[arg-type]


def test_build_timetable_from_occupancy_collects_all_key_and_slot_errors() -> None:
    """Invalid keys and invalid slot lists across all entries are collected together."""
    bad_occupied = {
        "": ["1-1"],
        "   ": ["9-1"],
        "CS001": ["1-z", "8-2"],
        "CS002": "1-1",
    }
    with pytest.raises(ValidationError) as exc_info:
        timetable_builder.build_timetable_from_occupancy(bad_occupied)  # type: ignore[arg-type]

    message = str(exc_info.value)
    assert "CS001" in message
    assert "CS002" in message
    assert len(exc_info.value.errors) >= 4


def _make_course(code: str, slots: list[str]) -> Course:
    return Course(
        code=code,
        name=f"Course {code}",
        credits=3,
        category="必修",
        teacher="Prof. Test",
        capacity=50,
        enrolled=10,
        room="CS101",
        slots=slots,
    )


def _make_activity(
    activity_id: str,
    act_date: date,
    start: time,
    end: time,
) -> Activity:
    return Activity(
        activity_id=activity_id,
        name=f"Activity {activity_id}",
        date=act_date,
        start_time=start,
        end_time=end,
        category="社團",
        capacity=30,
        registered=5,
        required_equipment=[],
        room="AUD101",
    )


def test_build_timetable_projects_courses_and_activities_with_overlap_order() -> None:
    """Courses and activities project to 7x12 matrix with courses before activities on overlap."""
    student = Student(
        student_id="S001",
        name="Alice",
        department="CS",
        credit_limit=25,
        enrolled_courses=["CS001"],
        enrolled_activities=["A01"],
    )
    courses = {"CS001": _make_course("CS001", ["1-1", "1-2"])}
    # 2026-12-14 is Monday (isoweekday == 1); 09:00-10:00 overlaps period 2 (09:10-10:00)
    activities = {
        "A01": _make_activity("A01", date(2026, 12, 14), time(9, 0), time(10, 0)),
    }
    student_before = copy.deepcopy(student)
    courses_before = copy.deepcopy(courses)
    activities_before = copy.deepcopy(activities)

    result = timetable_builder.build_timetable(student, courses, activities)

    assert result[0][0] == ["CS001"]
    assert result[0][1] == ["CS001", "A01"]
    assert student == student_before
    assert courses == courses_before
    assert activities == activities_before


def test_build_timetable_break_only_activity_occupies_zero_cells() -> None:
    """An activity falling entirely in a break occupies no cells."""
    student = Student(
        student_id="S002",
        name="Bob",
        department="CS",
        credit_limit=25,
        enrolled_courses=[],
        enrolled_activities=["A_BREAK"],
    )
    activities = {
        "A_BREAK": _make_activity("A_BREAK", date(2026, 12, 14), time(12, 0), time(12, 10)),
    }

    result = timetable_builder.build_timetable(student, {}, activities)

    assert all(cell == [] for row in result for cell in row)


def test_build_timetable_empty_enrollments_returns_empty_matrix() -> None:
    """Student with no enrolled courses or activities returns an empty 7x12 matrix."""
    student = Student(
        student_id="S003",
        name="Carol",
        department="CS",
        credit_limit=25,
        enrolled_courses=[],
        enrolled_activities=[],
    )

    result = timetable_builder.build_timetable(student, {}, {})

    assert len(result) == DAY_COUNT
    assert all(len(row) == PERIOD_COUNT for row in result)
    assert all(cell == [] for row in result for cell in row)


def test_build_timetable_missing_course_raises_not_found() -> None:
    """Missing enrolled course ID propagates NotFoundError."""
    student = Student(
        student_id="S004",
        name="Dave",
        department="CS",
        credit_limit=25,
        enrolled_courses=["MISSING_C"],
        enrolled_activities=[],
    )

    with pytest.raises(NotFoundError):
        timetable_builder.build_timetable(student, {}, {})


def test_build_timetable_missing_activity_raises_not_found() -> None:
    """Missing enrolled activity ID propagates NotFoundError."""
    student = Student(
        student_id="S005",
        name="Eve",
        department="CS",
        credit_limit=25,
        enrolled_courses=[],
        enrolled_activities=["MISSING_A"],
    )

    with pytest.raises(NotFoundError):
        timetable_builder.build_timetable(student, {}, {})


def test_format_timetable_empty_matrix_and_no_names() -> None:
    """Empty timetable formats header and 12 rows of EMPTY_CELL_LABEL."""
    timetable = timetable_builder.build_timetable_from_occupancy({})
    text = timetable_builder.format_timetable(timetable)

    lines = text.split("\n")
    assert len(lines) == 13
    assert lines[0] == "節次\t一\t二\t三\t四\t五\t六\t日"
    assert lines[1] == "1\t" + "\t".join(["空堂"] * 7)
    assert lines[10] == "a\t" + "\t".join(["空堂"] * 7)
    assert lines[12] == "c\t" + "\t".join(["空堂"] * 7)


def test_format_timetable_with_names_mapping_fallback_and_overlap() -> None:
    """format_timetable maps known IDs, falls back to code, and joins overlaps with '/'."""
    timetable = timetable_builder.build_timetable_from_occupancy(
        {
            "CS001": ["2-8", "4-3"],
            "A01": ["2-8"],
        }
    )
    names = {"CS001": "程式設計"}
    timetable_before = copy.deepcopy(timetable)
    names_before = copy.deepcopy(names)

    text = timetable_builder.format_timetable(timetable, names=names)
    lines = text.split("\n")

    # Period "8" is at line index 8 (header=0, 1..8 -> index 8); Tuesday is column index 2 (after period)
    row_8_cols = lines[8].split("\t")
    assert row_8_cols[0] == "8"
    assert row_8_cols[2] == "程式設計/A01"

    # Period "3" is at line index 3; Thursday is column index 4
    row_3_cols = lines[3].split("\t")
    assert row_3_cols[4] == "程式設計"

    assert timetable == timetable_before
    assert names == names_before


def test_format_timetable_invalid_timetable_raises_validation_error() -> None:
    """Invalid timetable matrix raises ValidationError."""
    with pytest.raises(ValidationError):
        timetable_builder.format_timetable([[]])  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_names", [["CS001"], "not-a-dict", 123])
def test_format_timetable_invalid_names_raises_validation_error(bad_names: object) -> None:
    """Non-dict, non-None names argument raises ValidationError."""
    timetable = timetable_builder.build_timetable_from_occupancy({})
    with pytest.raises(ValidationError):
        timetable_builder.format_timetable(timetable, names=bad_names)  # type: ignore[arg-type]
