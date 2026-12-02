from datamodel import Course, DuplicateIdError


def add_course(
    course_list: dict[str, Course],
    course: Course
) -> None:
    if course.code in course_list:
        raise DuplicateIdError(f"課程 {course.code} 已經在課程清單內")
    course_list[course.code] = course

def create_course(
    code: str,
    name: str,
    credits: int,
    category: str,
    teacher: str,
    capacity: int,
    enrolled: int,
    room: str,
    slots: list[str]
) -> Course:
    return Course(
        code=code,
        name=name,
        credits=credits,
        category=category,
        teacher=teacher,
        capacity=capacity,
        enrolled=enrolled,
        room=room,
        slots=slots
    )

def find_course_by_code(
    course_list: dict[str, Course],
    course_code: str
) -> Course:
    return course_list.get(course_code)

