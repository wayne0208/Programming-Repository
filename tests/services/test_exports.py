"""Export contract tests for the services package."""

import services
from services import activity_service, classroom_allocator, conflict_checker


def test_services_exports_public_modules() -> None:
    """Verify services.__all__ and public submodule exports."""
    assert services.__all__ == ["activity_service", "classroom_allocator", "conflict_checker"]
    assert services.activity_service is activity_service
    assert services.conflict_checker is conflict_checker
    assert services.classroom_allocator is classroom_allocator


def test_activity_service_exports_expected_callables() -> None:
    """Verify activity_service exposes all three documented functions."""
    expected = [
        "update_activity",
        "register_for_activity",
        "cancel_activity",
    ]
    for name in expected:
        assert callable(getattr(activity_service, name))


def test_classroom_allocator_exports_expected_callables() -> None:
    """Verify classroom_allocator exposes all five documented functions."""
    expected = [
        "check_room_conflicts",
        "evaluate_classroom",
        "find_suitable_classrooms",
        "diagnose_unmet_conditions",
        "allocate_classroom",
    ]
    for name in expected:
        assert callable(getattr(classroom_allocator, name))
