"""Shared time-slot conflict checking services."""

from datamodel import DAYS, PERIODS, ValidationError


def _validate_slots(slots: list[str], label: str) -> None:
    """Validate that slots is a list of properly formatted '<day>-<period>' strings."""
    errors: list[str] = []
    if not isinstance(slots, list):
        errors.append(f"{label} 必須為 list，實際為 {type(slots).__name__}")
        raise ValidationError(errors)

    for idx, slot in enumerate(slots):
        if (
            not isinstance(slot, str)
            or len(slot) != 3
            or slot[0] not in DAYS
            or slot[1] != "-"
            or slot[2] not in PERIODS
        ):
            errors.append(f"{label}[{idx}] 時段格式不合法：{slot!r}")

    if errors:
        raise ValidationError(errors)


def sort_slots(slots: list[str]) -> list[str]:
    """Validate and sort time slots ascending by (day, period)."""
    _validate_slots(slots, "slots")
    return sorted(slots, key=lambda slot: (int(slot[0]), PERIODS.index(slot[2])))
