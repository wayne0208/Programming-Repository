import pytest

from data_manager import student_manager
from datamodel import DuplicateIdError, NotFoundError, Student, ValidationError

"""create_student"""


def test_create_student_success() -> None:
    student = student_manager.create_student(
        student_id="1150999",
        name="測試學生",
        department="資工系",
        credit_limit=25,
        enrolled_courses=["CS001", "CS002"],
        enrolled_activities=["ACT001"],
    )

    assert isinstance(student, Student)
    assert student.student_id == "1150999"
    assert student.name == "測試學生"
    assert student.department == "資工系"
    assert student.credit_limit == 25
    assert student.enrolled_courses == ["CS001", "CS002"]
    assert student.enrolled_activities == ["ACT001"]


def test_create_student_requires_all_six_arguments() -> None:
    with pytest.raises(TypeError):
        student_manager.create_student("1150999", "測試學生")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "field_override",
    [
        pytest.param({"student_id": "   "}, id="invalid_student_id_blank"),
        pytest.param({"name": ""}, id="invalid_name_empty"),
        pytest.param({"department": "  "}, id="invalid_department_blank"),
        pytest.param({"credit_limit": 0}, id="invalid_credit_limit_zero"),
        pytest.param({"credit_limit": -5}, id="invalid_credit_limit_negative"),
        pytest.param({"credit_limit": True}, id="invalid_credit_limit_bool"),
        pytest.param({"enrolled_courses": None}, id="invalid_enrolled_courses_none"),
        pytest.param({"enrolled_courses": ["CS001", ""]}, id="invalid_enrolled_courses_blank_item"),
        pytest.param({"enrolled_courses": ["CS001", "CS001"]}, id="invalid_enrolled_courses_duplicate"),
        pytest.param({"enrolled_activities": None}, id="invalid_enrolled_activities_none"),
        pytest.param({"enrolled_activities": ["   "]}, id="invalid_enrolled_activities_blank_item"),
        pytest.param({"enrolled_activities": ["ACT01", "ACT01"]}, id="invalid_enrolled_activities_duplicate"),
    ],
)
def test_create_student_each_field_invalid(field_override: dict[str, object]) -> None:
    valid_args: dict[str, object] = {
        "student_id": "1150999",
        "name": "測試學生",
        "department": "資工系",
        "credit_limit": 25,
        "enrolled_courses": ["CS001"],
        "enrolled_activities": [],
    }
    valid_args.update(field_override)

    with pytest.raises(ValidationError):
        student_manager.create_student(**valid_args)  # type: ignore[arg-type]


"""add_student"""


def test_add_student_success(seed_data, make_student_sample) -> None:
    new_student = make_student_sample(student_id="1150999")
    student_manager.add_student(seed_data.students, new_student)

    assert "1150999" in seed_data.students
    assert seed_data.students["1150999"] == new_student


def test_add_student_duplicate_does_not_overwrite(seed_data, make_student_sample) -> None:
    original_student = seed_data.students["1150101"]
    init_count = len(seed_data.students)
    dup_student = make_student_sample(student_id="1150101", name="被竄改的姓名")

    with pytest.raises(DuplicateIdError):
        student_manager.add_student(seed_data.students, dup_student)

    assert len(seed_data.students) == init_count
    assert seed_data.students["1150101"] == original_student


def test_add_student_bulk(seed_data, make_student_sample) -> None:
    init_count = len(seed_data.students)
    total_add = 100
    students = [make_student_sample(student_id=f"TEST_{i}") for i in range(total_add)]
    for student in students:
        student_manager.add_student(seed_data.students, student)

    assert len(seed_data.students) == init_count + total_add
    for student in students:
        assert seed_data.students[student.student_id] == student


def test_add_student_to_empty_dict(make_student_sample) -> None:
    students: dict[str, Student] = {}
    new_student = make_student_sample(student_id="NEW001")

    student_manager.add_student(students, new_student)

    assert len(students) == 1
    assert students["NEW001"] == new_student


def test_add_student_twice_same_new_id(make_student_sample) -> None:
    students: dict[str, Student] = {}
    s1 = make_student_sample(student_id="NEW001", name="第一次")
    s2 = make_student_sample(student_id="NEW001", name="第二次")

    student_manager.add_student(students, s1)
    with pytest.raises(DuplicateIdError):
        student_manager.add_student(students, s2)
    assert students["NEW001"] == s1


"""find_student_by_id"""


def test_find_student_by_id_success(seed_data, make_student_sample) -> None:
    target_student = make_student_sample(student_id="1150999")
    test_students: dict[str, Student] = {}
    student_manager.add_student(seed_data.students, target_student)
    student_manager.add_student(test_students, target_student)

    assert student_manager.find_student_by_id(seed_data.students, target_student.student_id) == target_student
    assert student_manager.find_student_by_id(test_students, target_student.student_id) == target_student


def test_find_student_by_id_not_found(seed_data) -> None:
    with pytest.raises(NotFoundError):
        student_manager.find_student_by_id(seed_data.students, "NOT_EXIST")


"""replace_student"""


def test_replace_student_same_id_success(seed_data, make_student_sample) -> None:
    new_student = make_student_sample(student_id="1150101", name="更新姓名")
    student_manager.replace_student(seed_data.students, "1150101", new_student)

    assert seed_data.students["1150101"] == new_student
    assert seed_data.students["1150101"].name == "更新姓名"


def test_replace_student_not_found(make_student_sample) -> None:
    students: dict[str, Student] = {}
    new_student = make_student_sample(student_id="1150999")

    with pytest.raises(NotFoundError):
        student_manager.replace_student(students, "1150999", new_student)
    assert students == {}


def test_replace_student_change_id_success(make_student_sample) -> None:
    old_id = "S001"
    new_id = "S002"
    old_student = make_student_sample(student_id=old_id)
    new_student = make_student_sample(student_id=new_id, name="新學號學生")
    students: dict[str, Student] = {old_id: old_student}

    student_manager.replace_student(students, old_id, new_student)

    assert old_id not in students
    assert students[new_id] == new_student


def test_replace_student_colliding_id_leaves_dict_unchanged(make_student_sample) -> None:
    student1 = make_student_sample(student_id="S001", name="學生一")
    student2 = make_student_sample(student_id="S002", name="學生二")
    new_student = make_student_sample(student_id="S002", name="衝突學生")
    students: dict[str, Student] = {"S001": student1, "S002": student2}

    with pytest.raises(DuplicateIdError):
        student_manager.replace_student(students, "S001", new_student)

    assert list(students.keys()) == ["S001", "S002"]
    assert students["S001"] == student1
    assert students["S002"] == student2


"""delete_student"""


def test_delete_student_success(seed_data) -> None:
    student_manager.delete_student(seed_data.students, "1150101")

    assert seed_data.students.get("1150101") is None


def test_delete_student_not_found(seed_data) -> None:
    with pytest.raises(NotFoundError):
        student_manager.delete_student(seed_data.students, "NOT_EXIST")


def test_delete_student_repeated_delete(seed_data) -> None:
    student_manager.delete_student(seed_data.students, "1150101")

    assert seed_data.students.get("1150101") is None
    with pytest.raises(NotFoundError):
        student_manager.delete_student(seed_data.students, "1150101")
