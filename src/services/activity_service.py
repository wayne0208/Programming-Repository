"""Cross-table activity update, registration, and cancellation services."""

from datamodel import Activity, Classroom, Course, NotFoundError, Student, ValidationError
from services import classroom_allocator


def update_activity(
    activities: dict[str, Activity],
    new_activity: Activity,
    classrooms: dict[str, Classroom],
    courses: dict[str, Course],
) -> None:
    """Validate and replace an existing activity in place atomically."""
    if new_activity.activity_id not in activities:
        raise NotFoundError(f"找不到活動代號：{new_activity.activity_id}")
    if new_activity.room is not None and new_activity.room not in classrooms:
        raise NotFoundError(f"找不到教室代號：{new_activity.room}")

    errors: list[str] = []
    if new_activity.registered > new_activity.capacity:
        errors.append(f"已報名人數超過活動容量：已報名 {new_activity.registered} 人，容量 {new_activity.capacity} 人")
    if new_activity.room is not None:
        errors.extend(
            classroom_allocator.evaluate_classroom(
                new_activity,
                classrooms[new_activity.room],
                courses,
                activities,
            )
        )

    if errors:
        raise ValidationError(errors)

    activities[new_activity.activity_id] = new_activity


def register_for_activity(
    activities: dict[str, Activity],
    activity_id: str,
    classrooms: dict[str, Classroom],
    count: int = 1,
) -> None:
    """Increase activity.registered by count after checking activity and classroom capacities."""
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValidationError("count 必須為大於或等於 1 的整數")
    if activity_id not in activities:
        raise NotFoundError(f"找不到活動代號：{activity_id}")

    activity = activities[activity_id]
    if activity.room is not None and activity.room not in classrooms:
        raise NotFoundError(f"找不到教室代號：{activity.room}")

    after = activity.registered + count
    errors: list[str] = []
    if after > activity.capacity:
        errors.append(f"報名人數超過活動容量：報名後 {after} 人，活動容量 {activity.capacity} 人")
    if activity.room is not None:
        room_capacity = classrooms[activity.room].capacity
        if after > room_capacity:
            errors.append(f"報名人數超過教室容量：報名後 {after} 人，教室容量 {room_capacity} 人")

    if errors:
        raise ValidationError(errors)

    activity.registered = after


def cancel_activity(
    activities: dict[str, Activity],
    activity_id: str,
    students: dict[str, Student] | None = None,
) -> None:
    """Remove an activity and optionally clean its ID from every student's enrolled_activities."""
    if activity_id not in activities:
        raise NotFoundError(f"找不到活動代號：{activity_id}")

    activities.pop(activity_id)
    if students is not None:
        for student in students.values():
            if activity_id in student.enrolled_activities:
                student.enrolled_activities.remove(activity_id)
