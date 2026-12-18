"""Timetable construction and text formatting functions."""

from __future__ import annotations

from datamodel import PERIODS, Activity, Course, Student, ValidationError
from services import conflict_checker
from timetable._validation import DAY_COUNT, PERIOD_COUNT, parse_slot, validate_timetable

DAY_HEADERS: tuple[str, ...] = ("一", "二", "三", "四", "五", "六", "日")
EMPTY_CELL_LABEL: str = "空堂"


def build_timetable_from_occupancy(
    occupied: dict[str, list[str]],
) -> list[list[list[str]]]:
    """Convert an occupancy mapping into a fresh 7x12 timetable matrix."""
    if not isinstance(occupied, dict):
        raise ValidationError(f"occupied 必須為 dict，實際為 {type(occupied).__name__}")

    errors: list[str] = []
    for occupant_id, slots in occupied.items():
        if not isinstance(occupant_id, str) or occupant_id.strip() == "":
            errors.append(f"occupied 的鍵必須為非空字串：{occupant_id!r}")
        try:
            conflict_checker.sort_slots(slots)
        except ValidationError as exc:
            for err in exc.errors:
                errors.append(f"occupied[{occupant_id!r}]: {err}")

    if errors:
        raise ValidationError(errors)

    timetable: list[list[list[str]]] = [[[] for _ in range(PERIOD_COUNT)] for _ in range(DAY_COUNT)]
    for occupant_id, slots in occupied.items():
        for slot in slots:
            day_idx, period_idx = parse_slot(slot)
            cell = timetable[day_idx][period_idx]
            if occupant_id not in cell:
                cell.append(occupant_id)

    return timetable


def build_timetable(
    student: Student,
    courses: dict[str, Course],
    activities: dict[str, Activity],
) -> list[list[list[str]]]:
    """Build a personal 7x12 timetable matrix for a student."""
    occupied = conflict_checker.collect_student_occupancy(student, courses, activities)
    return build_timetable_from_occupancy(occupied)


def format_timetable(
    timetable: list[list[list[str]]],
    names: dict[str, str] | None = None,
) -> str:
    """Format a 7x12 timetable matrix into a tab-delimited text table."""
    validate_timetable(timetable)
    if names is not None and not isinstance(names, dict):
        raise ValidationError(f"names 必須為 dict 或 None，實際為 {type(names).__name__}")

    header = "節次\t" + "\t".join(DAY_HEADERS)
    lines: list[str] = [header]
    for period_idx, period in enumerate(PERIODS):
        cells: list[str] = []
        for day_idx in range(DAY_COUNT):
            occupants = timetable[day_idx][period_idx]
            if not occupants:
                cells.append(EMPTY_CELL_LABEL)
            elif names is None:
                cells.append("/".join(occupants))
            else:
                cells.append("/".join(names.get(code, code) for code in occupants))
        lines.append(f"{period}\t" + "\t".join(cells))

    return "\n".join(lines)
