import pytest

from data_manager import course_manager
from datamodel import Course, DuplicateIdError, NotFoundError, ValidationError

"""delete_course"""


def test_delete_course_success(seed_data):
    course_manager.delete_course(seed_data.courses, "CS001")

    assert seed_data.courses.get("CS001") is None


def test_delete_course_none(seed_data):
    with pytest.raises(NotFoundError):
        course_manager.delete_course(seed_data.courses, "test000")


def test_delete_course_keep_delete(seed_data):
    course_manager.delete_course(seed_data.courses, "CS001")

    assert seed_data.courses.get("CS001") is None
    for _ in range(1000):
        with pytest.raises(NotFoundError):
            course_manager.delete_course(seed_data.courses, "CS001")


"""replace_course"""


def test_replace_course_success(seed_data, make_course_sample):
    new_course: Course = make_course_sample(code="CS001", name="test")
    course_manager.replace_course(seed_data.courses, new_course.code, new_course)

    assert seed_data.courses[new_course.code] == new_course
    assert seed_data.courses[new_course.code].name == new_course.name


def test_replace_course_none(make_course_sample):
    courses: dict[str, Course] = {}
    new_course: Course = make_course_sample()

    with pytest.raises(NotFoundError):
        course_manager.replace_course(courses, new_course.code, new_course)


def test_replace_course_change_code(make_course_sample):
    old_code = "test001"
    new_code = "test002"
    old_course = make_course_sample(code=old_code)
    new_course = make_course_sample(code=new_code)
    courses: dict[str, Course] = {old_code: old_course}
    course_manager.replace_course(courses, old_code, new_course)

    assert courses.get(old_code) is None
    assert courses[new_code] == new_course


def test_replace_course_existing_course(seed_data, make_course_sample):
    course1 = make_course_sample(code="test001")
    course2 = make_course_sample(code="test002")
    new_course = make_course_sample(code="test002", name="diff")
    courses: dict[str, Course] = {"test001": course1, "test002": course2}

    with pytest.raises(DuplicateIdError):
        course_manager.replace_course(courses, "test001", new_course)
    assert courses["test001"] == course1
    assert courses["test002"] == course2
    assert courses["test002"] != new_course


"""find_course"""


def test_find_course_by_code_success(seed_data, make_course_sample):
    target_course = make_course_sample(code="test001")
    test_courses: dict[str, Course] = {}
    course_manager.add_course(seed_data.courses, target_course)
    course_manager.add_course(test_courses, target_course)

    assert course_manager.find_course_by_code(seed_data.courses, target_course.code) == target_course
    assert course_manager.find_course_by_code(test_courses, target_course.code) == target_course


def test_find_course_by_code_none(seed_data, make_course_sample):
    target_course = make_course_sample(code="test001")

    with pytest.raises(NotFoundError):
        course_manager.find_course_by_code(seed_data.courses, target_course.code)


"""create_course"""


def test_create_course_success():
    course = course_manager.create_course(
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
            "1-2",
        ],
    )
    assert isinstance(course, Course)
    assert course.code == "test001"


@pytest.mark.parametrize(
    "field_override",
    [
        pytest.param({"code": "   "}, id="invalid_code_blank"),
        pytest.param({"name": ""}, id="invalid_name_empty"),
        pytest.param({"credits": 0}, id="invalid_credits_below_min"),
        pytest.param({"category": "未知類別"}, id="invalid_category_not_in_allowed"),
        pytest.param({"teacher": "  "}, id="invalid_teacher_blank"),
        pytest.param({"capacity": 0}, id="invalid_capacity_below_min"),
        pytest.param({"enrolled": -1}, id="invalid_enrolled_negative"),
        pytest.param({"room": ""}, id="invalid_room_empty"),
        pytest.param({"slots": ["9-9"]}, id="invalid_slots_format"),
    ],
)
def test_create_course_each_field_invalid(field_override):
    valid_args = {
        "code": "CS101",
        "name": "計算機概論",
        "credits": 3,
        "category": "必修",
        "teacher": "王老師",
        "capacity": 50,
        "enrolled": 0,
        "room": "E101",
        "slots": ["1-1", "1-2"],
    }
    valid_args.update(field_override)

    with pytest.raises(ValidationError):
        course_manager.create_course(**valid_args)


"""add_course"""


def test_add_course_success(seed_data, make_course_sample):
    new_course = make_course_sample()
    course_manager.add_course(seed_data.courses, new_course)

    assert "test001" in seed_data.courses
    assert seed_data.courses["test001"] == new_course


def test_add_course_duplicate(seed_data, make_course_sample):
    dup_course = make_course_sample(code="CS001")

    with pytest.raises(DuplicateIdError):
        course_manager.add_course(seed_data.courses, dup_course)


def test_add_course_moretime(seed_data, make_course_sample):
    init_count = len(seed_data.courses)
    total_add = 1000
    courses = [make_course_sample(code=f"test00{i}") for i in range(total_add)]
    for course in courses:
        course_manager.add_course(seed_data.courses, course)

    assert len(seed_data.courses) == init_count + total_add
    for course in courses:
        assert seed_data.courses[course.code] == course


def test_add_course_duplicate_does_not_overwrite(seed_data, make_course_sample):
    original_course = seed_data.courses["CS001"]
    init_count = len(seed_data.courses)
    dup_course = make_course_sample(code="CS001", name="被竄改的課名")

    with pytest.raises(DuplicateIdError):
        course_manager.add_course(seed_data.courses, dup_course)

    assert len(seed_data.courses) == init_count
    assert seed_data.courses["CS001"] == original_course


def test_add_course_to_empty_dict(make_course_sample):
    courses: dict[str, Course] = {}
    new_course = make_course_sample(code="NEW001")

    course_manager.add_course(courses, new_course)

    assert len(courses) == 1
    assert courses["NEW001"] == new_course


def test_add_course_twice_same_new_code(make_course_sample):
    courses: dict[str, Course] = {}
    c1 = make_course_sample(code="NEW001", name="第一次")
    c2 = make_course_sample(code="NEW001", name="第二次")

    course_manager.add_course(courses, c1)
    with pytest.raises(DuplicateIdError):
        course_manager.add_course(courses, c2)
