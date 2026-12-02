import pytest

from datamodel import Course, Student, load_seed_data


@pytest.fixture
def seed_data():
    return load_seed_data()[0]


@pytest.fixture
def make_course_sample():
    """課程工廠：沒傳入的欄位自動給合法預設值，想測哪個欄位就只傳哪個。"""

    def _factory(**overrides) -> Course:
        defaults = {
            "code": "test001",
            "name": "test",
            "credits": 2,
            "category": "選修",
            "teacher": "testman",
            "capacity": 10,
            "enrolled": 3,
            "room": "197189",
            "slots": ["1-1", "1-2"],
        }
        defaults.update(overrides)
        return Course(**defaults)

    return _factory


@pytest.fixture
def make_student_sample():
    """學生工廠：沒傳入的欄位自動給合法預設值，想測哪個欄位就只傳哪個。"""

    def _factory(**overrides) -> Student:
        defaults = {
            "student_id": "S001",
            "name": "測試學生",
            "department": "資工系",
            "credit_limit": 25,
            "enrolled_courses": ["CS001"],
            "enrolled_activities": [],
        }
        defaults.update(overrides)
        return Student(**defaults)

    return _factory
