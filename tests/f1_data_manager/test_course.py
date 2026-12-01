import pytest

from datamodel import Course, DuplicateIdError
from f1_data_manager.course_manager import add_course, create_course

"""create_course"""

def test_create_course_success():
    course = create_course(
        code="test001",
        name="test",
        credits=3,
        category="必修",
        teacher="testman",
        capacity=50,
        enrolled=5,
        room="A101",
        slots=[
            "1-1",
            "1-2"
        ]
    )
    assert isinstance(course, Course)
    assert course.code == "test001"

"""add_course"""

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

def test_add_course_duplicate_does_not_overwrite(seed_data, make_course_sample):
    original_course = seed_data.courses["CS001"]
    init_count = len(seed_data.courses)
    dup_course = make_course_sample(code="CS001", name="被竄改的課名")

    with pytest.raises(DuplicateIdError):
        add_course(seed_data.courses, dup_course)

    assert len(seed_data.courses) == init_count
    assert seed_data.courses["CS001"] == original_course

def test_add_course_to_empty_dict(make_course_sample):
    courses: dict[str, Course] = {}
    new_course = make_course_sample(code="NEW001")

    add_course(courses, new_course)

    assert len(courses) == 1
    assert courses["NEW001"] == new_course

def test_add_course_twice_same_new_code(make_course_sample):
    courses: dict[str, Course] = {}
    c1 = make_course_sample(code="NEW001", name="第一次")
    c2 = make_course_sample(code="NEW001", name="第二次")

    add_course(courses, c1)
    with pytest.raises(DuplicateIdError):
        add_course(courses, c2)
