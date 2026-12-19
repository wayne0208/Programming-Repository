"""Tests for the data_manager package root public export seam."""

import data_manager
from data_manager import activity_manager, course_manager, student_manager


def test_data_manager_exports_managers_in_all() -> None:
    assert data_manager.__all__ == ["activity_manager", "course_manager", "student_manager"]
    assert data_manager.activity_manager is activity_manager
    assert data_manager.course_manager is course_manager
    assert data_manager.student_manager is student_manager


def test_activity_manager_exposes_seven_functions() -> None:
    expected_functions = (
        "create_activity",
        "add_activity",
        "find_activity_by_id",
        "replace_activity",
        "delete_activity",
        "find_activities_by_date",
        "find_activities_by_name",
    )
    for fn_name in expected_functions:
        fn = getattr(activity_manager, fn_name, None)
        assert callable(fn), f"activity_manager.{fn_name} should be callable"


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


def test_student_manager_exposes_five_crud_functions() -> None:
    expected_functions = (
        "create_student",
        "add_student",
        "find_student_by_id",
        "replace_student",
        "delete_student",
    )
    for fn_name in expected_functions:
        fn = getattr(student_manager, fn_name, None)
        assert callable(fn), f"student_manager.{fn_name} should be callable"
