"""Student CRUD operations for the data_manager package."""

from datamodel import DuplicateIdError, NotFoundError, Student


def add_student(
    student_list: dict[str, Student],
    student: Student,
) -> None:
    """將 Student 物件以 student_id 為鍵加入學生字典。"""
    if student.student_id in student_list:
        raise DuplicateIdError(f"學生 {student.student_id} 已經在學生清單內；")
    student_list[student.student_id] = student


def create_student(
    student_id: str,
    name: str,
    department: str,
    credit_limit: int,
    enrolled_courses: list[str],
    enrolled_activities: list[str],
) -> Student:
    """建立並回傳經過驗證的 Student 實體。"""
    return Student(
        student_id=student_id,
        name=name,
        department=department,
        credit_limit=credit_limit,
        enrolled_courses=enrolled_courses,
        enrolled_activities=enrolled_activities,
    )


def find_student_by_id(
    student_list: dict[str, Student],
    student_id: str,
) -> Student:
    """依學號從學生字典中查詢並回傳對應的 Student 實體。"""
    if student_id not in student_list:
        raise NotFoundError(f"學號 {student_id} 不在學生清單內；")
    return student_list[student_id]


def replace_student(
    student_list: dict[str, Student],
    student_id: str,
    new_student: Student,
) -> None:
    """以新的 Student 物件整筆替換學生字典中的既有學生（支援同時變更學號）。"""
    if student_id not in student_list:
        raise NotFoundError(f"學號 {student_id} 不在學生清單內；")
    if new_student.student_id != student_id and new_student.student_id in student_list:
        raise DuplicateIdError(
            f"即將把學生原學號為 {student_id} 的學號改為 {new_student.student_id}，"
            f"但 {new_student.student_id} 已經在學生清單內；"
        )
    student_list.pop(student_id)
    student_list[new_student.student_id] = new_student


def delete_student(
    student_list: dict[str, Student],
    student_id: str,
) -> None:
    """依學號從學生字典中移除指定學生。"""
    if student_id not in student_list:
        raise NotFoundError(f"學號 {student_id} 不在學生清單內；")
    student_list.pop(student_id)
