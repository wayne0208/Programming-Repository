import copy

import pytest

from datamodel import Course, DuplicateIdError, load_seed_data
from f1_data_manager.course_manager import add_course

seed, warnings = load_seed_data()

def test_add_course_success(make_course):
    data = copy.deepcopy(seed)
    new_course = make_course()
    add_course(data.courses, new_course)

    assert "test001" in data.courses
    assert data.courses["test001"] == new_course

def test_add_course_duplicate(make_course):
    data = copy.deepcopy(seed)
    dup_course = make_course(code="CS001")

    with pytest.raises(DuplicateIdError):
        add_course(data.courses, dup_course)
