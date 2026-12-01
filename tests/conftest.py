import pytest

from datamodel import Course


@pytest.fixture
def make_course():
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
