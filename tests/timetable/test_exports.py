"""Export contract tests for the timetable package."""

import timetable
from timetable import timetable_builder, timetable_query


def test_timetable_exports_submodules() -> None:
    """Verify timetable.__all__ and public submodule exports."""
    assert timetable.__all__ == ["timetable_builder", "timetable_query"]
    assert timetable.timetable_builder is timetable_builder
    assert timetable.timetable_query is timetable_query
