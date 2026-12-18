"""Timetable query and statistics functions."""

from __future__ import annotations

from datamodel import DAYS, PERIODS, Course, NotFoundError, Student, ValidationError
from timetable._validation import (
    PERIOD_COUNT,
    format_slot,
    parse_day,
    parse_period,
    parse_slot,
    slot_linear_index,
    validate_timetable,
)

__all__ = [
    "calculate_total_credits",
    "count_daily_periods",
    "count_gap_periods",
    "find_free_blocks",
    "find_overlapping_cells",
    "find_slots_by_code",
    "query_by_day",
    "query_by_period",
    "query_slot",
]


def query_slot(timetable: list[list[list[str]]], slot: str) -> list[str]:
    """Return a fresh copy of occupant codes for the given slot."""
    validate_timetable(timetable)
    day_idx, period_idx = parse_slot(slot)
    return list(timetable[day_idx][period_idx])


def query_by_day(timetable: list[list[list[str]]], day: str) -> dict[str, list[str]]:
    """Return {period: occupants} for all non-empty periods on the given day."""
    validate_timetable(timetable)
    day_idx = parse_day(day)
    return {PERIODS[period_idx]: list(cell) for period_idx, cell in enumerate(timetable[day_idx]) if cell}


def query_by_period(timetable: list[list[list[str]]], period: str) -> dict[str, list[str]]:
    """Return {day: occupants} for all non-empty days at the given period."""
    validate_timetable(timetable)
    period_idx = parse_period(period)
    return {
        DAYS[day_idx]: list(day_row[period_idx]) for day_idx, day_row in enumerate(timetable) if day_row[period_idx]
    }


def find_slots_by_code(timetable: list[list[list[str]]], code: str) -> list[str]:
    """Return all slots occupied by the given course or activity code in (day, period) order."""
    validate_timetable(timetable)
    if not isinstance(code, str) or code.strip() == "":
        raise ValidationError(f"code 必須為非空字串，實際為 {code!r}")
    return [
        format_slot(day_idx, period_idx)
        for day_idx, day_row in enumerate(timetable)
        for period_idx, cell in enumerate(day_row)
        if code in cell
    ]


def find_free_blocks(
    timetable: list[list[list[str]]],
    start_slot: str,
    end_slot: str,
    min_length: int = 1,
) -> list[list[str]]:
    """Find contiguous free slot blocks within [start_slot, end_slot], split at day boundaries."""
    validate_timetable(timetable)

    errors: list[str] = []
    start_pos: tuple[int, int] | None = None
    end_pos: tuple[int, int] | None = None

    try:
        start_pos = parse_slot(start_slot, label="start_slot")
    except ValidationError as exc:
        errors.extend(exc.errors)

    try:
        end_pos = parse_slot(end_slot, label="end_slot")
    except ValidationError as exc:
        errors.extend(exc.errors)

    if not isinstance(min_length, int) or isinstance(min_length, bool) or min_length < 1:
        errors.append(f"min_length 必須為大於等於 1 的整數（不可為 bool），實際為 {min_length!r}")

    if start_pos is not None and end_pos is not None:
        if slot_linear_index(*start_pos) > slot_linear_index(*end_pos):
            errors.append(f"start_slot ({start_slot!r}) 不可晚於 end_slot ({end_slot!r})")

    if errors:
        raise ValidationError(errors)

    assert start_pos is not None and end_pos is not None
    start_day, start_period = start_pos
    end_day, end_period = end_pos

    blocks: list[list[str]] = []
    for day_idx in range(start_day, end_day + 1):
        p_start = start_period if day_idx == start_day else 0
        p_end = end_period if day_idx == end_day else PERIOD_COUNT - 1
        current_block: list[str] = []

        for period_idx in range(p_start, p_end + 1):
            if not timetable[day_idx][period_idx]:
                current_block.append(format_slot(day_idx, period_idx))
            else:
                if len(current_block) >= min_length:
                    blocks.append(current_block)
                current_block = []

        if len(current_block) >= min_length:
            blocks.append(current_block)

    return blocks


def find_overlapping_cells(timetable: list[list[list[str]]]) -> dict[str, list[str]]:
    """Return {slot: occupants} for all cells with 2 or more occupants in (day, period) order."""
    validate_timetable(timetable)
    return {
        format_slot(day_idx, period_idx): list(cell)
        for day_idx, day_row in enumerate(timetable)
        for period_idx, cell in enumerate(day_row)
        if len(cell) >= 2
    }


def count_daily_periods(timetable: list[list[list[str]]]) -> dict[str, int]:
    """Count occupied periods per day across all 7 days (multi-occupant cells count as 1)."""
    validate_timetable(timetable)
    return {DAYS[day_idx]: sum(1 for cell in day_row if cell) for day_idx, day_row in enumerate(timetable)}


def count_gap_periods(timetable: list[list[list[str]]]) -> dict[str, int]:
    """Count empty periods strictly between the first and last occupied period of each day."""
    validate_timetable(timetable)
    gaps: dict[str, int] = {}
    for day_idx, day_row in enumerate(timetable):
        occupied_indices = [period_idx for period_idx, cell in enumerate(day_row) if cell]
        if len(occupied_indices) <= 1:
            gaps[DAYS[day_idx]] = 0
        else:
            span = occupied_indices[-1] - occupied_indices[0] + 1
            gaps[DAYS[day_idx]] = span - len(occupied_indices)
    return gaps


def calculate_total_credits(student: Student, courses: dict[str, Course]) -> int:
    """Calculate total credits for student's enrolled courses (activities ignored)."""
    missing = [code for code in student.enrolled_courses if code not in courses]
    if missing:
        raise NotFoundError(f"找不到已選課程代號：{', '.join(missing)}")
    return sum(courses[code].credits for code in student.enrolled_courses)
