"""Shared validation and indexing helpers for the timetable package."""

from datamodel import DAYS, PERIODS, ValidationError

DAY_COUNT: int = len(DAYS)
PERIOD_COUNT: int = len(PERIODS)


def parse_slot(slot: object, label: str = "slot") -> tuple[int, int]:
    """Validate a '<day>-<period>' slot string and return (day_index, period_index)."""
    if not isinstance(slot, str) or len(slot) != 3 or slot[0] not in DAYS or slot[1] != "-" or slot[2] not in PERIODS:
        raise ValidationError(f"{label} 時段格式不合法：{slot!r}")
    return (DAYS.index(slot[0]), PERIODS.index(slot[2]))


def parse_day(day: object) -> int:
    """Validate a day code in DAYS and return its 0-based index."""
    if not isinstance(day, str) or len(day) != 1 or day not in DAYS:
        raise ValidationError(f"星期代號必須為屬於 {DAYS!r} 的單一字元，實際為 {day!r}")
    return DAYS.index(day)


def parse_period(period: object) -> int:
    """Validate a period code in PERIODS and return its 0-based index."""
    if not isinstance(period, str) or len(period) != 1 or period not in PERIODS:
        raise ValidationError(f"節次代號必須為屬於 {PERIODS!r} 的單一字元，實際為 {period!r}")
    return PERIODS.index(period)


def validate_timetable(timetable: object) -> None:
    """Validate that timetable is a 7x12 matrix of lists of non-blank strings."""
    if not isinstance(timetable, list):
        raise ValidationError(f"timetable 必須為 list，實際為 {type(timetable).__name__}")
    if len(timetable) != DAY_COUNT:
        raise ValidationError(f"timetable 必須包含 {DAY_COUNT} 天，實際為 {len(timetable)}")

    errors: list[str] = []
    for day_idx, day_row in enumerate(timetable):
        if not isinstance(day_row, list):
            errors.append(f"timetable[{day_idx}] 必須為 list，實際為 {type(day_row).__name__}")
            continue
        if len(day_row) != PERIOD_COUNT:
            errors.append(f"timetable[{day_idx}] 必須包含 {PERIOD_COUNT} 節，實際為 {len(day_row)}")
            continue
        for period_idx, cell in enumerate(day_row):
            if not isinstance(cell, list):
                errors.append(f"timetable[{day_idx}][{period_idx}] 必須為 list，實際為 {type(cell).__name__}")
                continue
            for item_idx, item in enumerate(cell):
                if not isinstance(item, str) or item.strip() == "":
                    errors.append(f"timetable[{day_idx}][{period_idx}][{item_idx}] 必須為非空字串：{item!r}")

    if errors:
        raise ValidationError(errors)


def format_slot(day_idx: int, period_idx: int) -> str:
    """Format 0-based (day_idx, period_idx) into '<day>-<period>'."""
    return f"{DAYS[day_idx]}-{PERIODS[period_idx]}"


def slot_linear_index(day_idx: int, period_idx: int) -> int:
    """Convert (day_idx, period_idx) to a linear 0..83 index."""
    return day_idx * PERIOD_COUNT + period_idx
