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
    course_manager.replace_course(seed_data.courses, new_course)

    assert seed_data.courses[new_course.code] == new_course
    assert seed_data.courses[new_course.code].name == new_course.name


def test_replace_course_none(make_course_sample):
    courses: dict[str, Course] = {}
    new_course: Course = make_course_sample()

    with pytest.raises(NotFoundError):
        course_manager.replace_course(courses, new_course)
    assert courses == {}


def test_replace_course_unregistered_code_leaves_dict_unchanged(make_course_sample):
    old_course = make_course_sample(code="test001")
    new_course = make_course_sample(code="test002")
    courses: dict[str, Course] = {"test001": old_course}

    with pytest.raises(NotFoundError):
        course_manager.replace_course(courses, new_course)

    assert courses == {"test001": old_course}


def test_replace_course_rejects_three_arguments(make_course_sample):
    old_course = make_course_sample(code="test001")
    new_course = make_course_sample(code="test001", name="new")
    courses: dict[str, Course] = {"test001": old_course}

    with pytest.raises(TypeError):
        course_manager.replace_course(courses, "test001", new_course)  # type: ignore[call-arg]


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


"""find_courses_by_teacher"""


def test_find_courses_by_teacher_seed_and_custom(seed_data, make_course_sample):
    seed_result = course_manager.find_courses_by_teacher(seed_data.courses, "郭大爺")
    assert isinstance(seed_result, list)
    assert seed_result == ["CS001"]

    c1 = make_course_sample(code="C1", teacher="王老師")
    c2 = make_course_sample(code="C2", teacher="李老師")
    c3 = make_course_sample(code="C3", teacher="王老師")
    c4 = make_course_sample(code="C4", teacher="王老師 ")
    courses = {"C3": c3, "C2": c2, "C1": c1, "C4": c4}

    result = course_manager.find_courses_by_teacher(courses, "王老師")
    assert isinstance(result, list)
    assert result == ["C3", "C1"]


def test_find_courses_by_teacher_empty_match(seed_data):
    seed_result = course_manager.find_courses_by_teacher(seed_data.courses, "不存在的老師")
    empty_result = course_manager.find_courses_by_teacher({}, "王老師")
    assert isinstance(seed_result, list)
    assert seed_result == []
    assert isinstance(empty_result, list)
    assert empty_result == []


def test_find_courses_by_teacher_returns_fresh_isolated_list(make_course_sample):
    c1 = make_course_sample(code="C1", teacher="王老師")
    courses = {"C1": c1}

    result = course_manager.find_courses_by_teacher(courses, "王老師")
    assert isinstance(result, list)
    assert result == ["C1"]

    result.pop()
    result.append("NEW")
    result.clear()

    assert list(courses.keys()) == ["C1"]
    second_result = course_manager.find_courses_by_teacher(courses, "王老師")
    assert second_result == ["C1"]
    assert second_result is not result


@pytest.mark.parametrize(
    "invalid_teacher",
    [
        pytest.param("", id="empty_string"),
        pytest.param("   ", id="whitespace_only"),
        pytest.param(None, id="none"),
        pytest.param(123, id="non_string_int"),
    ],
)
def test_find_courses_by_teacher_invalid_raises_validation_error(seed_data, invalid_teacher):
    with pytest.raises(ValidationError):
        course_manager.find_courses_by_teacher(seed_data.courses, invalid_teacher)


"""find_courses_by_day"""


def test_find_courses_by_day_seed_and_multislot(seed_data, make_course_sample):
    seed_result = course_manager.find_courses_by_day(seed_data.courses, "2")
    assert isinstance(seed_result, list)
    assert seed_result == ["CS001", "CS002", "CS006", "CS007", "CS015"]

    c1 = make_course_sample(code="C1", slots=["1-1", "3-2", "5-3"])
    c2 = make_course_sample(code="C2", slots=["2-1", "2-2"])
    c3 = make_course_sample(code="C3", slots=["3-1", "3-2"])
    courses = {"C3": c3, "C2": c2, "C1": c1}

    result = course_manager.find_courses_by_day(courses, "3")
    assert isinstance(result, list)
    assert result == ["C3", "C1"]


def test_find_courses_by_day_empty_match(seed_data):
    seed_result = course_manager.find_courses_by_day(seed_data.courses, "7")
    empty_result = course_manager.find_courses_by_day({}, "1")
    assert isinstance(seed_result, list)
    assert seed_result == []
    assert isinstance(empty_result, list)
    assert empty_result == []


def test_find_courses_by_day_returns_fresh_isolated_list(make_course_sample):
    c1 = make_course_sample(code="C1", slots=["1-1", "1-2"])
    courses = {"C1": c1}

    result = course_manager.find_courses_by_day(courses, "1")
    assert isinstance(result, list)
    assert result == ["C1"]

    result.pop()
    result.append("NEW")
    result.clear()

    assert list(courses.keys()) == ["C1"]
    second_result = course_manager.find_courses_by_day(courses, "1")
    assert second_result == ["C1"]
    assert second_result is not result


@pytest.mark.parametrize(
    "invalid_day",
    [
        pytest.param("", id="empty_string"),
        pytest.param("   ", id="whitespace_only"),
        pytest.param("8", id="out_of_range_day"),
        pytest.param("12", id="multi_char_substring_of_days"),
        pytest.param("Mon", id="non_numeric_day_name"),
        pytest.param(None, id="none"),
        pytest.param(1, id="non_string_int"),
    ],
)
def test_find_courses_by_day_invalid_raises_validation_error(seed_data, invalid_day):
    with pytest.raises(ValidationError):
        course_manager.find_courses_by_day(seed_data.courses, invalid_day)


"""find_courses_by_category"""


def test_find_courses_by_category_seed_and_custom(seed_data, make_course_sample):
    required = course_manager.find_courses_by_category(seed_data.courses, "必修")
    assert isinstance(required, list)
    assert required == [
        "CS001",
        "CS003",
        "CS004",
        "CS005",
        "CS006",
        "CS007",
        "CS008",
        "CS013",
        "CS014",
    ]

    elective = course_manager.find_courses_by_category(seed_data.courses, "選修")
    assert isinstance(elective, list)
    assert elective == [
        "CS002",
        "CS009",
        "CS010",
        "CS011",
        "CS012",
        "CS015",
        "CS016",
        "CS017",
        "CS018",
        "CS019",
        "CS020",
    ]

    c1 = make_course_sample(code="C1", category="必修")
    c2 = make_course_sample(code="C2", category="選修")
    c3 = make_course_sample(code="C3", category="必修")
    courses = {"C3": c3, "C2": c2, "C1": c1}
    custom_result = course_manager.find_courses_by_category(courses, "必修")
    assert isinstance(custom_result, list)
    assert custom_result == ["C3", "C1"]


def test_find_courses_by_category_empty_match(make_course_sample):
    c1 = make_course_sample(code="C1", category="必修")
    no_match = course_manager.find_courses_by_category({"C1": c1}, "選修")
    empty_result = course_manager.find_courses_by_category({}, "必修")
    assert isinstance(no_match, list)
    assert no_match == []
    assert isinstance(empty_result, list)
    assert empty_result == []


def test_find_courses_by_category_returns_fresh_isolated_list(make_course_sample):
    c1 = make_course_sample(code="C1", category="選修")
    courses = {"C1": c1}

    result = course_manager.find_courses_by_category(courses, "選修")
    assert isinstance(result, list)
    assert result == ["C1"]

    result.pop()
    result.append("NEW")
    result.clear()

    assert list(courses.keys()) == ["C1"]
    second_result = course_manager.find_courses_by_category(courses, "選修")
    assert second_result == ["C1"]
    assert second_result is not result


@pytest.mark.parametrize(
    "invalid_category",
    [
        pytest.param("", id="empty_string"),
        pytest.param("   ", id="whitespace_only"),
        pytest.param("通識", id="unknown_category"),
        pytest.param("必選", id="partial_or_mixed_category"),
        pytest.param(None, id="none"),
        pytest.param(123, id="non_string_int"),
    ],
)
def test_find_courses_by_category_invalid_raises_validation_error(seed_data, invalid_category):
    with pytest.raises(ValidationError):
        course_manager.find_courses_by_category(seed_data.courses, invalid_category)


"""find_courses_by_remaining_seats & composition"""


def test_find_courses_by_remaining_seats_default_and_boundaries(seed_data, make_course_sample):
    seed_default = course_manager.find_courses_by_remaining_seats(seed_data.courses)
    assert isinstance(seed_default, list)
    assert "CS006" in seed_default  # 45 - 44 == 1
    assert "CS011" not in seed_default  # 30 - 30 == 0
    assert "CS014" not in seed_default  # 50 - 50 == 0
    assert seed_default == [code for code in seed_data.courses if code not in {"CS011", "CS014"}]

    c_over = make_course_sample(code="C_OVER", capacity=10, enrolled=12)  # -2
    c_full = make_course_sample(code="C_FULL", capacity=10, enrolled=10)  # 0
    c_exact = make_course_sample(code="C_EXACT", capacity=10, enrolled=7)  # 3
    c_more = make_course_sample(code="C_MORE", capacity=10, enrolled=2)  # 8
    courses = {
        "C_OVER": c_over,
        "C_FULL": c_full,
        "C_EXACT": c_exact,
        "C_MORE": c_more,
    }

    default_res = course_manager.find_courses_by_remaining_seats(courses)
    assert isinstance(default_res, list)
    assert default_res == ["C_EXACT", "C_MORE"]
    assert course_manager.find_courses_by_remaining_seats(courses, min_seats=0) == [
        "C_FULL",
        "C_EXACT",
        "C_MORE",
    ]
    assert course_manager.find_courses_by_remaining_seats(courses, min_seats=3) == [
        "C_EXACT",
        "C_MORE",
    ]
    assert course_manager.find_courses_by_remaining_seats(courses, min_seats=8) == ["C_MORE"]


def test_find_courses_by_remaining_seats_empty_match(make_course_sample):
    c_full = make_course_sample(code="C_FULL", capacity=10, enrolled=10)
    full_result = course_manager.find_courses_by_remaining_seats({"C_FULL": c_full})
    empty_result = course_manager.find_courses_by_remaining_seats({}, min_seats=0)
    assert isinstance(full_result, list)
    assert full_result == []
    assert isinstance(empty_result, list)
    assert empty_result == []


def test_find_courses_by_remaining_seats_returns_fresh_isolated_list(make_course_sample):
    c1 = make_course_sample(code="C1", capacity=10, enrolled=5)
    courses = {"C1": c1}

    result = course_manager.find_courses_by_remaining_seats(courses)
    assert isinstance(result, list)
    assert result == ["C1"]

    result.pop()
    result.append("C2")
    result.clear()

    assert list(courses.keys()) == ["C1"]
    second_result = course_manager.find_courses_by_remaining_seats(courses)
    assert second_result == ["C1"]
    assert second_result is not result


def test_find_courses_single_source_of_truth_after_replace(make_course_sample):
    c1 = make_course_sample(
        code="C1",
        name="舊課名",
        teacher="王老師",
        category="必修",
        slots=["1-1"],
        capacity=20,
        enrolled=5,
    )
    courses = {"C1": c1}

    codes = course_manager.find_courses_by_teacher(courses, "王老師")
    assert codes == ["C1"]

    updated = make_course_sample(
        code="C1",
        name="新課名",
        teacher="王老師",
        category="必修",
        slots=["1-1"],
        capacity=20,
        enrolled=18,
    )
    course_manager.replace_course(courses, updated)

    assert courses[codes[0]] is updated
    assert course_manager.find_course_by_code(courses, codes[0]) == updated
    assert courses[codes[0]].name == "新課名"


def test_find_courses_multi_criteria_intersection(seed_data, make_course_sample):
    r_cat = course_manager.find_courses_by_category(seed_data.courses, "必修")
    r_day = course_manager.find_courses_by_day(seed_data.courses, "5")
    r_seats = course_manager.find_courses_by_remaining_seats(seed_data.courses, min_seats=5)
    assert all(isinstance(r, list) for r in (r_cat, r_day, r_seats))

    cat_and_day = [c for c in r_cat if c in set(r_day)]
    combined_seed = [c for c in cat_and_day if c in set(r_seats)]
    assert combined_seed == ["CS008", "CS013"]

    c1 = make_course_sample(
        code="C1", teacher="林老師", category="選修", slots=["2-1", "4-2"], capacity=20, enrolled=15
    )
    c2 = make_course_sample(code="C2", teacher="林老師", category="選修", slots=["2-3"], capacity=20, enrolled=20)
    c3 = make_course_sample(code="C3", teacher="陳老師", category="選修", slots=["2-4"], capacity=20, enrolled=10)
    c4 = make_course_sample(code="C4", teacher="林老師", category="必修", slots=["2-5"], capacity=20, enrolled=10)
    c5 = make_course_sample(
        code="C5", teacher="林老師", category="選修", slots=["2-6"], capacity=20, enrolled=12
    )
    courses = {"C5": c5, "C2": c2, "C3": c3, "C4": c4, "C1": c1}

    r_teacher = course_manager.find_courses_by_teacher(courses, "林老師")
    r_day_custom = course_manager.find_courses_by_day(courses, "2")
    r_cat_custom = course_manager.find_courses_by_category(courses, "選修")
    r_seats_custom = course_manager.find_courses_by_remaining_seats(courses)
    assert all(isinstance(r, list) for r in (r_teacher, r_day_custom, r_cat_custom, r_seats_custom))

    combined_custom = [c for c in r_teacher if c in set(r_day_custom)]
    combined_custom = [c for c in combined_custom if c in set(r_cat_custom)]
    combined_custom = [c for c in combined_custom if c in set(r_seats_custom)]
    assert combined_custom == ["C5", "C1"]


@pytest.mark.parametrize(
    "invalid_min_seats",
    [
        pytest.param(-1, id="negative_int"),
        pytest.param(True, id="bool_true"),
        pytest.param(False, id="bool_false"),
        pytest.param("1", id="string_digit"),
        pytest.param(1.5, id="float"),
        pytest.param(None, id="none"),
    ],
)
def test_find_courses_by_remaining_seats_invalid_raises_validation_error(seed_data, invalid_min_seats):
    with pytest.raises(ValidationError):
        course_manager.find_courses_by_remaining_seats(seed_data.courses, invalid_min_seats)


