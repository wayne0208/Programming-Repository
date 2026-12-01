from datamodel import Course, DuplicateIdError


def add_course(
    course_list: dict[str, Course],
    course: Course
) -> None:
    if course.code in course_list:
        raise DuplicateIdError(f"課程 {course.code} 已經在課程清單內")
    course_list[course.code] = course
