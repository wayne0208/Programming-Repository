"""Tests for services.conflict_checker."""

import pytest

from datamodel import ValidationError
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
