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


def _slot_sort_key(slot: str) -> tuple[int, int]:
    """Return a (day, period_index) sort key for a validated slot string."""
    return (int(slot[0]), PERIODS.index(slot[2]))


def sort_slots(slots: list[str]) -> list[str]:
    """Validate and sort time slots ascending by (day, period)."""
    _validate_slots(slots, "slots")
    return sorted(slots, key=_slot_sort_key)


def find_overlapping_slots(slots_a: list[str], slots_b: list[str]) -> list[str]:
    """Validate two slot lists and return their deduplicated, sorted intersection."""
    _validate_slots(slots_a, "slots_a")
    _validate_slots(slots_b, "slots_b")
    overlap = set(slots_a) & set(slots_b)
    return sorted(overlap, key=_slot_sort_key)


def has_slot_conflict(slots_a: list[str], slots_b: list[str]) -> bool:
    """Return True if the two slot lists share at least one overlapping slot."""
    return len(find_overlapping_slots(slots_a, slots_b)) > 0
