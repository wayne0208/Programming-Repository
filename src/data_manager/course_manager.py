from datamodel import COURSE_CATEGORIES, DAYS, Course, DuplicateIdError, NotFoundError, ValidationError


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


def find_courses_by_teacher(
    course_list: dict[str, Course],
    teacher: str,
) -> dict[str, Course]:
    """依授課教師姓名精確篩選課程，回傳保留順序的新課程字典。"""
    if not isinstance(teacher, str) or not teacher.strip():
        raise ValidationError("teacher 必須為非空白字串")
    return {code: course for code, course in course_list.items() if course.teacher == teacher}


def find_courses_by_day(
    course_list: dict[str, Course],
    day: str,
) -> dict[str, Course]:
    """依上課星期（"1"～"7"）篩選課程，任一時段符合即納入結果。"""
    if not isinstance(day, str) or len(day) != 1 or day not in DAYS:
        raise ValidationError("day 必須為 '1'～'7' 的單一字元")
    return {
        code: course
        for code, course in course_list.items()
        if any(slot[0] == day for slot in course.slots)
    }


def find_courses_by_category(
    course_list: dict[str, Course],
    category: str,
) -> dict[str, Course]:
    """依課程必選修類別篩選課程，回傳保留順序的新課程字典。"""
    if not isinstance(category, str) or category not in COURSE_CATEGORIES:
        raise ValidationError("category 必須為允許的課程類別")
    return {code: course for code, course in course_list.items() if course.category == category}


def find_courses_by_remaining_seats(
    course_list: dict[str, Course],
    min_seats: int = 1,
) -> dict[str, Course]:
    """依剩餘名額下限篩選課程（預設至少 1 個名額），回傳保留順序的新課程字典。"""
    if not isinstance(min_seats, int) or isinstance(min_seats, bool) or min_seats < 0:
        raise ValidationError("min_seats 必須為大於等於 0 的整數")
    return {
        code: course
        for code, course in course_list.items()
        if course.capacity - course.enrolled >= min_seats
    }






