import pytest

from datamodel import Course, DuplicateIdError, load_seed_data
from f1_data_manager.course_manager import add_course


def test_add_course_success(seed_data, make_course_sample):
    new_course = make_course_sample()
    add_course(seed_data.courses, new_course)

    assert "test001" in seed_data.courses
    assert seed_data.courses["test001"] == new_course

def test_add_course_duplicate(seed_data, make_course_sample):
    dup_course = make_course_sample(code="CS001")

    with pytest.raises(DuplicateIdError):
        add_course(seed_data.courses, dup_course)

def test_add_course_moretime(seed_data, make_course_sample):
    init_count = len(seed_data.courses)
    total_add = 1000
    courses = [
        make_course_sample(code=f"test00{i}")
        for i in range(total_add)
    ]
    for course in courses:
        add_course(seed_data.courses, course)

    assert len(seed_data.courses) == init_count + total_add
    for course in courses:
        assert seed_data.courses[course.code] == course

