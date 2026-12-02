"""Tests for the data_manager package root public export seam."""

import data_manager
from data_manager import course_manager


def test_data_manager_exports_course_manager_in_all() -> None:
    assert data_manager.__all__ == ["course_manager"]
    assert data_manager.course_manager is course_manager


def test_course_manager_exposes_five_crud_functions() -> None:
    expected_functions = (
        "create_course",
        "add_course",
        "find_course_by_code",
        "replace_course",
        "delete_course",
    )
    for fn_name in expected_functions:
        fn = getattr(course_manager, fn_name, None)
        assert callable(fn), f"course_manager.{fn_name} should be callable"
