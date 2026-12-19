"""Classroom conflict checking, evaluation, filtering, and allocation services."""

from datamodel import Activity, Classroom, Course, NotFoundError, ValidationError
from services import conflict_checker


def _validate_exclude_ids(exclude_ids: set[str] | None) -> list[str]:
    """Return validation error messages if exclude_ids is neither None nor a set."""
    if exclude_ids is not None and not isinstance(exclude_ids, set):
        return [f"exclude_ids 必須為 set 或 None，實際為 {type(exclude_ids).__name__}"]
    return []


def check_room_conflicts(
    activity: Activity,
    room_id: str,
    courses: dict[str, Course],
    activities: dict[str, Activity],
    exclude_ids: set[str] | None = None,
) -> dict[str, list[str]]:
    """Check conflicts between an activity and existing courses/activities in a room."""
    errors: list[str] = []
    if not isinstance(room_id, str) or room_id.strip() == "":
        errors.append("room_id 必須為非空字串")
    errors.extend(_validate_exclude_ids(exclude_ids))
    if errors:
        raise ValidationError(errors)

    excluded = {activity.activity_id} | (exclude_ids or set())
    course_occupied = conflict_checker.collect_room_occupancy(
        room_id,
        courses,
        {},
        exclude_ids=excluded,
    )
    conflicts = conflict_checker.find_slot_conflicts(activity.slots, course_occupied)

    for aid, other in activities.items():
        if aid in excluded or other.activity_id in excluded:
            continue
        if other.room != room_id:
            continue
        if conflict_checker.activities_overlap(activity, other):
            conflicts[aid] = conflict_checker.find_overlapping_slots(activity.slots, other.slots)

    return conflicts


def evaluate_classroom(
    activity: Activity,
    classroom: Classroom,
    courses: dict[str, Course],
    activities: dict[str, Activity],
    exclude_ids: set[str] | None = None,
) -> list[str]:
    """Evaluate capacity, equipment, and time conflicts for a single classroom."""
    errors = _validate_exclude_ids(exclude_ids)
    if errors:
        raise ValidationError(errors)

    reasons: list[str] = []

    required_seats = max(activity.capacity, activity.registered)
    if classroom.capacity < required_seats:
        reasons.append(f"教室容量不足：需求 {required_seats} 人，教室容量 {classroom.capacity} 人")

    available_equipment = set(classroom.equipment)
    missing_equipment = [item for item in activity.required_equipment if item not in available_equipment]
    if missing_equipment:
        reasons.append(f"缺少設備：{', '.join(missing_equipment)}")

    conflicts = check_room_conflicts(activity, classroom.room_id, courses, activities, exclude_ids=exclude_ids)
    if conflicts:
        parts: list[str] = []
        for occupant_id, slots in conflicts.items():
            if slots:
                parts.append(f"{occupant_id}（{', '.join(slots)}）")
            else:
                parts.append(f"{occupant_id}（時間重疊）")
        reasons.append(f"時段衝突：{'、'.join(parts)}")

    return reasons


def find_suitable_classrooms(
    activity: Activity,
    classrooms: dict[str, Classroom],
    courses: dict[str, Course],
    activities: dict[str, Activity],
    exclude_ids: set[str] | None = None,
) -> list[str]:
    """Return room IDs (in insertion order) that satisfy all requirements for the activity."""
    errors = _validate_exclude_ids(exclude_ids)
    if errors:
        raise ValidationError(errors)

    suitable: list[str] = []
    for room_id, classroom in classrooms.items():
        if not evaluate_classroom(activity, classroom, courses, activities, exclude_ids=exclude_ids):
            suitable.append(room_id)
    return suitable


def diagnose_unmet_conditions(
    activity: Activity,
    classrooms: dict[str, Classroom],
    courses: dict[str, Course],
    activities: dict[str, Activity],
    exclude_ids: set[str] | None = None,
) -> dict[str, list[str]]:
    """Return unmet condition descriptions for every unsuitable classroom (in insertion order)."""
    errors = _validate_exclude_ids(exclude_ids)
    if errors:
        raise ValidationError(errors)

    unmet: dict[str, list[str]] = {}
    for room_id, classroom in classrooms.items():
        reasons = evaluate_classroom(activity, classroom, courses, activities, exclude_ids=exclude_ids)
        if reasons:
            unmet[room_id] = reasons
    return unmet


def allocate_classroom(
    activities: dict[str, Activity],
    activity_id: str,
    room_id: str,
    classrooms: dict[str, Classroom],
    courses: dict[str, Course],
) -> None:
    """Validate all conditions and assign room_id to activities[activity_id] atomically."""
    if activity_id not in activities:
        raise NotFoundError(f"找不到活動代號：{activity_id}")
    if room_id not in classrooms:
        raise NotFoundError(f"找不到教室代號：{room_id}")

    activity = activities[activity_id]
    reasons = evaluate_classroom(activity, classrooms[room_id], courses, activities)
    if reasons:
        raise ValidationError(reasons)

    activity.room = room_id
