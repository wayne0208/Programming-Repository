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
