"""Tests for timetable.timetable_query."""

from __future__ import annotations

import pytest

from datamodel import Course, NotFoundError, Student, ValidationError
from timetable import timetable_query


def _empty_timetable() -> list[list[list[str]]]:
    return [[[] for _ in range(12)] for _ in range(7)]


class TestQuerySlot:
    def test_returns_occupants_copy_for_valid_slot(self) -> None:
        tt = _empty_timetable()
        tt[1][9] = ["CS001", "A01"]  # slot "2-a"

        result = timetable_query.query_slot(tt, "2-a")
        assert result == ["CS001", "A01"]

        # Mutating returned list must not mutate timetable
        result.append("EXTRA")
        assert tt[1][9] == ["CS001", "A01"]

    def test_returns_empty_list_for_free_slot(self) -> None:
        tt = _empty_timetable()
        assert timetable_query.query_slot(tt, "1-1") == []

    @pytest.mark.parametrize("bad_slot", ["", "1", "0-1", "8-1", "1-0", "1-d", "11", 123, None])
    def test_invalid_slot_raises_validation_error(self, bad_slot: object) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.query_slot(tt, bad_slot)  # type: ignore[arg-type]

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.query_slot([], "1-1")


class TestQueryByDay:
    def test_returns_occupied_periods_ordered_and_fresh(self) -> None:
        tt = _empty_timetable()
        tt[1][6] = ["A01"]  # 2-7
        tt[1][7] = ["CS001"]  # 2-8
        tt[1][9] = ["CS002"]  # 2-a

        result = timetable_query.query_by_day(tt, "2")
        assert list(result.keys()) == ["7", "8", "a"]
        assert result == {"7": ["A01"], "8": ["CS001"], "a": ["CS002"]}

        # Fresh copy check
        result["7"].append("MUTATED")
        assert tt[1][6] == ["A01"]

    def test_returns_empty_dict_for_free_day(self) -> None:
        tt = _empty_timetable()
        tt[0][0] = ["CS001"]
        assert timetable_query.query_by_day(tt, "2") == {}

    @pytest.mark.parametrize("bad_day", ["", "0", "8", "12", "a", 1, None])
    def test_invalid_day_raises_validation_error(self, bad_day: object) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.query_by_day(tt, bad_day)  # type: ignore[arg-type]

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.query_by_day([], "1")


class TestQueryByPeriod:
    def test_returns_occupied_days_ordered_and_fresh(self) -> None:
        tt = _empty_timetable()
        tt[0][2] = ["CS001"]  # 1-3
        tt[3][2] = ["CS002", "A01"]  # 4-3
        tt[6][2] = ["CS003"]  # 7-3

        result = timetable_query.query_by_period(tt, "3")
        assert list(result.keys()) == ["1", "4", "7"]
        assert result == {"1": ["CS001"], "4": ["CS002", "A01"], "7": ["CS003"]}

        result["1"].append("MUTATED")
        assert tt[0][2] == ["CS001"]

    def test_returns_empty_dict_when_period_free_all_week(self) -> None:
        tt = _empty_timetable()
        tt[0][0] = ["CS001"]
        assert timetable_query.query_by_period(tt, "c") == {}

    @pytest.mark.parametrize("bad_period", ["", "0", "d", "10", "A", 3, None])
    def test_invalid_period_raises_validation_error(self, bad_period: object) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.query_by_period(tt, bad_period)  # type: ignore[arg-type]

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.query_by_period([], "1")


class TestFindSlotsByCode:
    def test_finds_all_slots_in_day_period_order(self) -> None:
        tt = _empty_timetable()
        tt[3][2] = ["CS001"]  # 4-3
        tt[1][9] = ["A01", "CS001"]  # 2-a
        tt[1][7] = ["CS001"]  # 2-8
        tt[1][8] = ["CS001"]  # 2-9
        tt[0][0] = ["CS002"]  # 1-1

        assert timetable_query.find_slots_by_code(tt, "CS001") == ["2-8", "2-9", "2-a", "4-3"]

    def test_returns_empty_list_when_absent(self) -> None:
        tt = _empty_timetable()
        tt[0][0] = ["CS001"]
        assert timetable_query.find_slots_by_code(tt, "MISSING") == []

    @pytest.mark.parametrize("bad_code", ["", "   ", "\t\n", 123, None])
    def test_invalid_code_raises_validation_error(self, bad_code: object) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.find_slots_by_code(tt, bad_code)  # type: ignore[arg-type]

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.find_slots_by_code([], "CS001")


class TestFindFreeBlocks:
    def test_cross_day_query_with_min_length_and_no_day_bridging(self) -> None:
        tt = _empty_timetable()
        # Tuesday (day index 1) periods 7, 8, 9 occupied (indices 6, 7, 8)
        tt[1][6] = ["A01"]
        tt[1][7] = ["CS001"]
        tt[1][8] = ["CS001"]
        # Thursday (day index 3) period 3 occupied (index 2)
        tt[3][2] = ["CS001"]

        result = timetable_query.find_free_blocks(tt, "2-5", "4-4", min_length=3)
        assert result == [
            ["2-a", "2-b", "2-c"],
            ["3-1", "3-2", "3-3", "3-4", "3-5", "3-6", "3-7", "3-8", "3-9", "3-a", "3-b", "3-c"],
        ]

    def test_never_bridges_day_boundary(self) -> None:
        tt = _empty_timetable()
        # Only 1-c and 2-1 are free in range 1-b..2-2 if 1-b and 2-2 are occupied
        tt[0][10] = ["CS001"]  # 1-b
        tt[1][1] = ["CS002"]  # 2-2

        assert timetable_query.find_free_blocks(tt, "1-b", "2-2", min_length=1) == [["1-c"], ["2-1"]]
        assert timetable_query.find_free_blocks(tt, "1-b", "2-2", min_length=2) == []

    def test_single_slot_range_free_and_occupied(self) -> None:
        tt = _empty_timetable()
        assert timetable_query.find_free_blocks(tt, "2-5", "2-5") == [["2-5"]]
        tt[1][4] = ["CS001"]
        assert timetable_query.find_free_blocks(tt, "2-5", "2-5") == []

    def test_start_after_end_raises_validation_error(self) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.find_free_blocks(tt, "3-1", "2-c")

    @pytest.mark.parametrize("bad_min_length", [0, -1, True, False, "2", 1.5, None])
    def test_invalid_min_length_raises_validation_error(self, bad_min_length: object) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError):
            timetable_query.find_free_blocks(tt, "1-1", "1-3", min_length=bad_min_length)  # type: ignore[arg-type]

    def test_collects_multiple_parameter_errors(self) -> None:
        tt = _empty_timetable()
        with pytest.raises(ValidationError) as exc_info:
            timetable_query.find_free_blocks(tt, "bad1", "bad2", min_length=0)
        assert len(exc_info.value.errors) >= 3

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.find_free_blocks([], "1-1", "1-3")


class TestFindOverlappingCells:
    def test_returns_overlapping_cells_in_order_and_fresh(self) -> None:
        tt = _empty_timetable()
        tt[0][0] = ["CS001"]  # single occupant, ignored
        tt[1][9] = ["CS002", "A01"]  # 2-a
        tt[4][2] = ["CS003", "CS004", "A02"]  # 5-3

        result = timetable_query.find_overlapping_cells(tt)
        assert list(result.keys()) == ["2-a", "5-3"]
        assert result == {"2-a": ["CS002", "A01"], "5-3": ["CS003", "CS004", "A02"]}

        result["2-a"].append("MUTATED")
        assert tt[1][9] == ["CS002", "A01"]

    def test_returns_empty_dict_when_no_overlaps(self) -> None:
        tt = _empty_timetable()
        tt[0][0] = ["CS001"]
        assert timetable_query.find_overlapping_cells(tt) == {}

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.find_overlapping_cells([])


class TestCountDailyPeriods:
    def test_counts_all_seven_days_and_counts_multi_occupant_cell_once(self) -> None:
        tt = _empty_timetable()
        tt[1][6] = ["A01"]  # 2-7
        tt[1][7] = ["CS001", "A02"]  # 2-8 (overlap counts as 1)
        tt[1][8] = ["CS001"]  # 2-9
        tt[3][2] = ["CS002"]  # 4-3

        result = timetable_query.count_daily_periods(tt)
        assert list(result.keys()) == ["1", "2", "3", "4", "5", "6", "7"]
        assert result == {"1": 0, "2": 3, "3": 0, "4": 1, "5": 0, "6": 0, "7": 0}

    def test_empty_timetable_returns_all_zeros(self) -> None:
        tt = _empty_timetable()
        assert timetable_query.count_daily_periods(tt) == {
            "1": 0,
            "2": 0,
            "3": 0,
            "4": 0,
            "5": 0,
            "6": 0,
            "7": 0,
        }

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.count_daily_periods([])


class TestCountGapPeriods:
    def test_counts_gaps_strictly_between_first_and_last_occupied(self) -> None:
        tt = _empty_timetable()
        # Day 1: single occupied period -> 0 gaps
        tt[0][3] = ["CS001"]
        # Day 2: occupied periods 2 and 6 (indices 1, 5) -> 3 gaps (periods 3, 4, 5)
        tt[1][1] = ["CS001"]
        tt[1][5] = ["CS002"]
        # Day 3: contiguous periods 4, 5, 6 (indices 3, 4, 5) -> 0 gaps
        tt[2][3] = ["CS003"]
        tt[2][4] = ["CS003"]
        tt[2][5] = ["CS003"]
        # Day 4: occupied 1, 3, 6 (indices 0, 2, 5) -> gaps at 2, 4, 5 -> 3 gaps
        tt[3][0] = ["CS004"]
        tt[3][2] = ["A01", "CS005"]
        tt[3][5] = ["CS006"]

        result = timetable_query.count_gap_periods(tt)
        assert list(result.keys()) == ["1", "2", "3", "4", "5", "6", "7"]
        assert result == {"1": 0, "2": 3, "3": 0, "4": 3, "5": 0, "6": 0, "7": 0}

    def test_invalid_timetable_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            timetable_query.count_gap_periods([])


def _make_course(code: str, credits: int) -> Course:
    return Course(
        code=code,
        name=f"Course {code}",
        credits=credits,
        category="必修",
        teacher="Prof. Chen",
        capacity=60,
        enrolled=10,
        room="EC101",
        slots=["1-1"],
    )


def _make_student(
    enrolled_courses: list[str],
    enrolled_activities: list[str] | None = None,
) -> Student:
    return Student(
        student_id="1150101",
        name="Alice",
        department="CS",
        credit_limit=25,
        enrolled_courses=enrolled_courses,
        enrolled_activities=enrolled_activities or [],
    )


class TestCalculateTotalCredits:
    def test_sums_enrolled_course_credits_and_ignores_activities(self) -> None:
        courses = {
            "CS001": _make_course("CS001", 3),
            "CS002": _make_course("CS002", 4),
            "GE001": _make_course("GE001", 2),
        }
        student = _make_student(
            enrolled_courses=["CS001", "CS002"],
            enrolled_activities=["A01", "MISSING_ACT"],
        )

        assert timetable_query.calculate_total_credits(student, courses) == 7

    def test_returns_zero_when_no_enrolled_courses(self) -> None:
        courses = {"CS001": _make_course("CS001", 3)}
        student = _make_student(enrolled_courses=[], enrolled_activities=["A01"])

        assert timetable_query.calculate_total_credits(student, courses) == 0

    def test_collects_all_missing_course_codes_and_raises_not_found_error(self) -> None:
        courses = {"CS001": _make_course("CS001", 3)}
        student = _make_student(enrolled_courses=["CS001", "MISS1", "MISS2"])

        with pytest.raises(NotFoundError) as exc_info:
            timetable_query.calculate_total_credits(student, courses)

        msg = str(exc_info.value)
        assert "MISS1" in msg
        assert "MISS2" in msg
