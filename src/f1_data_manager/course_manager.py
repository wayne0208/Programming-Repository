from datamodel import Course, NotFoundError, Student, ValidationError


def add_course(
    courses: dict[str, Course],
    course: Course
) -> None:
    courses[course.code] = course
