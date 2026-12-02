from datamodel import Course, DuplicateIdError, NotFoundError


def add_course(
    course_list: dict[str, Course],
    course: Course
) -> None:
    if course.code in course_list:
        raise DuplicateIdError(f"課程 {course.code} 已經在課程清單內；")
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
    if course_code not in course_list:
        raise NotFoundError(f"課程編號 {course_code} 不在課程清單內；")
    return course_list[course_code]

def replace_course(
    course_list: dict[str, Course],
    course_code: str,
    new_course: Course
) -> None:
    if course_code not in course_list:
        raise NotFoundError(f"課程編號 {course_code} 不在課程清單內；")
    if new_course.code in course_list and new_course.code != course_code:
        raise DuplicateIdError(
        f"即將把課程原編號為 {course_code} 的課程編號改為 {new_course.code}，"
        f"但 {new_course.code} 已經在課程清單內；"
        )
    course_list.pop(course_code)
    course_list[new_course.code] = new_course

def delete_course(
        course_list: dict[str, Course],
        course_code: str
) -> None:
    if course_code not in course_list:
        raise NotFoundError(f"課程編號 {course_code} 不在課程清單內；")
    course_list.pop(course_code)


