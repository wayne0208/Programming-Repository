"""Acceptance and integration tests for the F3 timetable module."""

from __future__ import annotations

from datetime import date, time

import pytest

from datamodel import (
    DAYS,
    PERIODS,
    Activity,
    Course,
    NotFoundError,
    Student,
    ValidationError,
    load_seed_data,
)
from timetable import timetable_builder, timetable_query


def _make_course(code: str, name: str, credits: int, slots: list[str]) -> Course:
    return Course(
        code=code,
        name=name,
        credits=credits,
        category="必修",
        teacher="王教授",
        capacity=50,
        enrolled=10,
        room="EC101",
        slots=slots,
    )


def _make_activity(
    activity_id: str,
    name: str,
    act_date: date,
    start_time: time,
    end_time: time,
) -> Activity:
    return Activity(
        activity_id=activity_id,
        name=name,
        date=act_date,
        start_time=start_time,
        end_time=end_time,
        category="講座",
        capacity=100,
        registered=10,
        required_equipment=[],
        room="AUD101",
    )


def _make_student(
    student_id: str,
    enrolled_courses: list[str] | None = None,
    enrolled_activities: list[str] | None = None,
) -> Student:
    return Student(
        student_id=student_id,
        name="測試學生",
        department="資工系",
        credit_limit=25,
        enrolled_courses=enrolled_courses or [],
        enrolled_activities=enrolled_activities or [],
    )


def test_acceptance_matrix_dimensions_and_evening_period_indices() -> None:
    """Scenario 1: 7x12 matrix dimensions with a/b/c mapped to indices 9, 10, 11."""
    courses = {
        "CS901": _make_course("CS901", "夜間專題", 3, ["7-a", "7-b", "7-c"]),
    }
    student = _make_student("1159001", enrolled_courses=["CS901"])

    tt = timetable_builder.build_timetable(student, courses, {})

    assert len(tt) == 7
    assert all(len(day_row) == 12 for day_row in tt)
    assert tt[6][9] == ["CS901"]
    assert tt[6][10] == ["CS901"]
    assert tt[6][11] == ["CS901"]
    assert timetable_query.query_slot(tt, "7-a") == ["CS901"]
    assert timetable_query.query_slot(tt, "7-b") == ["CS901"]
    assert timetable_query.query_slot(tt, "7-c") == ["CS901"]
    assert timetable_query.query_by_period(tt, "a") == {"7": ["CS901"]}
    assert timetable_query.query_by_period(tt, "b") == {"7": ["CS901"]}
    assert timetable_query.query_by_period(tt, "c") == {"7": ["CS901"]}


def test_acceptance_single_course_multiple_meetings_per_week() -> None:
    """Scenario 2: Single course meeting multiple times/week populates all slots."""
    courses = {
        "CS101": _make_course("CS101", "程式設計", 3, ["4-3", "2-8", "2-9"]),
    }
    student = _make_student("1159002", enrolled_courses=["CS101"])

    tt = timetable_builder.build_timetable(student, courses, {})

    assert tt[1][7] == ["CS101"]
    assert tt[1][8] == ["CS101"]
    assert tt[3][2] == ["CS101"]
    assert timetable_query.find_slots_by_code(tt, "CS101") == ["2-8", "2-9", "4-3"]


def test_acceptance_multiple_courses_same_day_ordered_and_counted() -> None:
    """Scenario 3: Multiple courses on the same day ordered by PERIODS and counted."""
    courses = {
        "CS201": _make_course("CS201", "資料結構", 3, ["2-6", "2-7"]),
        "CS202": _make_course("CS202", "線性代數", 3, ["2-2"]),
        "CS203": _make_course("CS203", "專題討論", 1, ["2-c", "2-a"]),
    }
    student = _make_student("1159003", enrolled_courses=["CS201", "CS202", "CS203"])

    tt = timetable_builder.build_timetable(student, courses, {})
    day_schedule = timetable_query.query_by_day(tt, "2")

    assert list(day_schedule.keys()) == ["2", "6", "7", "a", "c"]
    assert day_schedule == {
        "2": ["CS202"],
        "6": ["CS201"],
        "7": ["CS201"],
        "a": ["CS203"],
        "c": ["CS203"],
    }
    assert timetable_query.count_daily_periods(tt) == {
        "1": 0,
        "2": 5,
        "3": 0,
        "4": 0,
        "5": 0,
        "6": 0,
        "7": 0,
    }


def test_acceptance_three_period_free_block_and_gap_count() -> None:
    """Scenario 4: Continuous 3-period free block hits exact 3, excludes 2, matches gaps."""
    tt = timetable_builder.build_timetable_from_occupancy(
        {
            "CS101": ["1-1"],
            "CS102": ["1-4"],
            "CS103": ["1-8"],
        }
    )

    # 1-2..1-3 (length 2) is excluded; 1-5..1-7 (length 3) is matched
    blocks = timetable_query.find_free_blocks(tt, "1-1", "1-8", min_length=3)
    assert blocks == [["1-5", "1-6", "1-7"]]

    # Gap periods between first (1-1) and last (1-8) occupied period: 2 + 3 = 5
    gaps = timetable_query.count_gap_periods(tt)
    assert gaps["1"] == 5
    assert sum(gaps.values()) == 5


def test_acceptance_cross_day_free_blocks_do_not_bridge_and_inverted_raises() -> None:
    """Scenario 5: Cross-day query splits at day boundaries; inverted range raises."""
    # Day 1 has 1-b, 1-c free (2 periods); Day 2 has 2-1, 2-2 free (2 periods).
    # Together across midnight that would be 4, but day boundaries must NOT bridge.
    tt = timetable_builder.build_timetable_from_occupancy(
        {
            "CS101": ["1-a", "2-3"],
        }
    )
    assert timetable_query.find_free_blocks(tt, "1-a", "2-3", min_length=3) == []

    # Cross-day query where each day has valid >=3 blocks returns separate day segments
    blocks = timetable_query.find_free_blocks(tt, "1-9", "3-2", min_length=3)
    assert blocks == [
        ["2-4", "2-5", "2-6", "2-7", "2-8", "2-9", "2-a", "2-b", "2-c"],
    ]

    with pytest.raises(ValidationError):
        timetable_query.find_free_blocks(tt, "3-1", "2-c")

    with pytest.raises(ValidationError):
        timetable_query.find_free_blocks(tt, "2-a", "2-9")


def test_acceptance_course_activity_overlap_and_format_timetable() -> None:
    """Scenario 6: Course + activity occupancy, overlapping cells, and formatting."""
    courses = {
        "CS001": _make_course("CS001", "程式設計", 3, ["2-8", "2-9"]),
    }
    activities = {
        # 2026-12-15 is Tuesday (isoweekday == 2); 14:00-16:00 overlaps periods 7 and 8
        "A01": _make_activity("A01", "校園講座", date(2026, 12, 15), time(14, 0), time(16, 0)),
    }
    student = _make_student(
        "1159006",
        enrolled_courses=["CS001"],
        enrolled_activities=["A01"],
    )

    tt = timetable_builder.build_timetable(student, courses, activities)

    assert timetable_query.find_overlapping_cells(tt) == {"2-8": ["CS001", "A01"]}
    assert timetable_query.count_daily_periods(tt)["2"] == 3

    names = {"CS001": "程式設計", "A01": "校園講座"}
    formatted = timetable_builder.format_timetable(tt, names)
    lines = formatted.splitlines()

    assert len(lines) == 13
    assert lines[0] == "節次\t一\t二\t三\t四\t五\t六\t日"
    # Period 7 is row index 7 (period_idx 6), Tuesday is column 2
    assert lines[7].split("\t")[2] == "校園講座"
    # Period 8 is row index 8 (period_idx 7), Tuesday is column 2
    assert lines[8].split("\t")[2] == "程式設計/校園講座"
    # Period 9 is row index 9 (period_idx 8), Tuesday is column 2
    assert lines[9].split("\t")[2] == "程式設計"
    assert lines[1].split("\t")[1] == "空堂"


def test_acceptance_seed_data_end_to_end() -> None:
    """Scenario 7: End-to-end verification on seed students 1150101 and 1150108."""
    seed, _ = load_seed_data()
    names = {code: course.name for code, course in seed.courses.items()}
    names |= {aid: act.name for aid, act in seed.activities.items()}

    # Student 1150101 (courses only)
    student_1 = seed.students["1150101"]
    tt_1 = timetable_builder.build_timetable(student_1, seed.courses, seed.activities)
    assert len(tt_1) == len(DAYS)
    assert all(len(row) == len(PERIODS) for row in tt_1)
    assert timetable_query.calculate_total_credits(student_1, seed.courses) == 21
    assert timetable_query.count_daily_periods(tt_1) == {
        "1": 5,
        "2": 6,
        "3": 3,
        "4": 2,
        "5": 5,
        "6": 0,
        "7": 0,
    }
    assert timetable_query.count_gap_periods(tt_1) == {
        "1": 0,
        "2": 4,
        "3": 0,
        "4": 0,
        "5": 7,
        "6": 0,
        "7": 0,
    }
    formatted_1 = timetable_builder.format_timetable(tt_1, names)
    assert len(formatted_1.splitlines()) == 13
    for code in student_1.enrolled_courses:
        assert seed.courses[code].name in formatted_1

    # Student 1150108 (courses + activity A06 at ["1-9", "1-a"])
    student_8 = seed.students["1150108"]
    tt_8 = timetable_builder.build_timetable(student_8, seed.courses, seed.activities)
    assert timetable_query.find_slots_by_code(tt_8, "A06") == ["1-9", "1-a"]
    assert timetable_query.calculate_total_credits(student_8, seed.courses) == 21
    assert timetable_query.count_daily_periods(tt_8) == {
        "1": 7,
        "2": 6,
        "3": 3,
        "4": 2,
        "5": 5,
        "6": 0,
        "7": 0,
    }
    assert timetable_query.count_gap_periods(tt_8) == {
        "1": 1,
        "2": 4,
        "3": 0,
        "4": 0,
        "5": 7,
        "6": 0,
        "7": 0,
    }
    formatted_8 = timetable_builder.format_timetable(tt_8, names)
    assert seed.activities["A06"].name in formatted_8
    for code in student_8.enrolled_courses:
        assert seed.courses[code].name in formatted_8


def test_acceptance_missing_course_or_activity_raises_not_found() -> None:
    """Scenario 8: Missing course or activity references raise NotFoundError."""
    courses = {
        "CS001": _make_course("CS001", "程式設計", 3, ["1-1"]),
    }
    activities = {
        "A01": _make_activity("A01", "講座", date(2026, 12, 15), time(15, 0), time(17, 0)),
    }

    student_missing_course = _make_student("1159008", enrolled_courses=["CS001", "CS999"])
    with pytest.raises(NotFoundError):
        timetable_builder.build_timetable(student_missing_course, courses, activities)
    with pytest.raises(NotFoundError):
        timetable_query.calculate_total_credits(student_missing_course, courses)

    student_missing_activity = _make_student(
        "1159009",
        enrolled_courses=["CS001"],
        enrolled_activities=["A999"],
    )
    with pytest.raises(NotFoundError):
        timetable_builder.build_timetable(student_missing_activity, courses, activities)
