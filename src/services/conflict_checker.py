"""Shared time-slot conflict checking services."""

from datamodel import DAYS, PERIODS, Activity, Course, NotFoundError, Student, ValidationError


def _collect_slot_errors(slots: list[str], label: str) -> list[str]:
    """Collect validation errors for a slot list without raising."""
    if not isinstance(slots, list):
        return [f"{label} 必須為 list，實際為 {type(slots).__name__}"]

    errors: list[str] = []
    for idx, slot in enumerate(slots):
        if (
            not isinstance(slot, str)
            or len(slot) != 3
            or slot[0] not in DAYS
            or slot[1] != "-"
            or slot[2] not in PERIODS
        ):
            errors.append(f"{label}[{idx}] 時段格式不合法：{slot!r}")
    return errors


def _validate_slots(slots: list[str], label: str) -> None:
    """Validate that slots is a list of properly formatted '<day>-<period>' strings."""
    errors = _collect_slot_errors(slots, label)
    if errors:
        raise ValidationError(errors)


def _slot_sort_key(slot: str) -> tuple[int, int]:
    """Return a (day, period_index) sort key for a validated slot string."""
    return (int(slot[0]), PERIODS.index(slot[2]))


def sort_slots(slots: list[str]) -> list[str]:
    """Validate and sort time slots ascending by (day, period)."""
    _validate_slots(slots, "slots")
    return sorted(slots, key=_slot_sort_key)


def find_overlapping_slots(slots_a: list[str], slots_b: list[str]) -> list[str]:
    """Validate two slot lists and return their deduplicated, sorted intersection."""
    _validate_slots(slots_a, "slots_a")
    _validate_slots(slots_b, "slots_b")
    overlap = set(slots_a) & set(slots_b)
    return sorted(overlap, key=_slot_sort_key)


def has_slot_conflict(slots_a: list[str], slots_b: list[str]) -> bool:
    """Return True if the two slot lists share at least one overlapping slot."""
    return len(find_overlapping_slots(slots_a, slots_b)) > 0


def find_slot_conflicts(
    target_slots: list[str],
    occupied: dict[str, list[str]],
) -> dict[str, list[str]]:
    """Find all occupants whose slots overlap with target_slots."""
    errors = _collect_slot_errors(target_slots, "target_slots")
    if not isinstance(occupied, dict):
        errors.append(f"occupied 必須為 dict，實際為 {type(occupied).__name__}")
    else:
        for occupant_id, slots in occupied.items():
            errors.extend(_collect_slot_errors(slots, f"occupied[{occupant_id!r}]"))

    if errors:
        raise ValidationError(errors)

    target_set = set(target_slots)
    conflicts: dict[str, list[str]] = {}
    for occupant_id, slots in occupied.items():
        overlap = target_set & set(slots)
        if overlap:
            conflicts[occupant_id] = sorted(overlap, key=_slot_sort_key)
    return conflicts


def collect_student_occupancy(
    student: Student,
    courses: dict[str, Course],
    activities: dict[str, Activity],
) -> dict[str, list[str]]:
    """Collect time slots of a student's enrolled courses and activities."""
    missing_courses = [code for code in student.enrolled_courses if code not in courses]
    missing_activities = [
        activity_id
        for activity_id in student.enrolled_activities
        if activity_id not in activities
    ]
    if missing_courses or missing_activities:
        parts: list[str] = []
        if missing_courses:
            parts.append(f"找不到課程代號：{', '.join(missing_courses)}")
        if missing_activities:
            parts.append(f"找不到活動代號：{', '.join(missing_activities)}")
        raise NotFoundError("；".join(parts))

    occupied: dict[str, list[str]] = {}
    for code in student.enrolled_courses:
        occupied[code] = list(courses[code].slots)
    for activity_id in student.enrolled_activities:
        occupied[activity_id] = list(activities[activity_id].slots)
    return occupied


def collect_room_occupancy(
    room: str,
    courses: dict[str, Course],
    activities: dict[str, Activity],
    exclude_ids: set[str] | None = None,
) -> dict[str, list[str]]:
    """Collect time slots of courses and activities occupying the given room."""
    if not isinstance(room, str) or room.strip() == "":
        raise ValidationError("room 必須為非空字串")

    excluded = exclude_ids if exclude_ids is not None else set()
    occupied: dict[str, list[str]] = {}
    for code, course in courses.items():
        if code in excluded or course.code in excluded:
            continue
        if course.room == room:
            occupied[code] = list(course.slots)
    for activity_id, activity in activities.items():
        if activity_id in excluded or activity.activity_id in excluded:
            continue
        if activity.room == room:
            occupied[activity_id] = list(activity.slots)
    return occupied


def activities_overlap(
    a: Activity,
    b: Activity,
) -> bool:
    """Return True if two activities occur on the same date with overlapping times."""
    return a.date == b.date and max(a.start_time, b.start_time) < min(a.end_time, b.end_time)
