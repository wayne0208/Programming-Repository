import time
from collections.abc import Iterable
from dataclasses import dataclass

from datamodel import Course

_TIMEOUT_CHECK_MASK = 0x3FF
# for mask in range(total_masks):


@dataclass(frozen=True)
class SearchResult:
    solutions: list[list[str]]
    visited_nodes: int
    elapsed_seconds: float
    timed_out: bool


def generate_candidate_courses(count: int) -> dict[str, Course]:

    courses: dict[str, Course] = {}
    for idx in range(1, count + 1):
        code = f"C{idx:02d}"
        day = ((idx - 1) % 5) + 1
        period = (((idx - 1) // 5) % 8) + 2
        credits = 3 if idx % 2 == 1 else 2
        course_type = "必修" if idx == 1 else "選修"
        courses[code] = Course(
            code,
            f"測試課程{idx:02d}",
            credits,
            course_type,
            f"教師{(idx - 1) % 4 + 1}",
            40,
            10,
            f"R{(idx - 1) % 3 + 1:02d}",
            [f"{day}-{period}"],
        )
    return courses


def _prepare_search_context(
    courses: dict[str, Course],
    must_codes: Iterable[str],
    blocked_slots: Iterable[str] | None,
) -> tuple[list[Course], list[Course], set[str], bool]:
    must_set = set(must_codes)
    blocked = set(blocked_slots or ())

    must_courses: list[Course] = []
    must_slots: set[str] = set()
    for code in sorted(must_set):
        course = courses.get(code)
        if course is None or course.enrolled >= course.capacity:
            return [], [], blocked, False
        slot_set = set(course.slots)
        if slot_set & blocked or slot_set & must_slots:
            return [], [], blocked, False
        must_courses.append(course)
        must_slots |= slot_set

    electives = [courses[code] for code in sorted(courses) if code not in must_set]
    return must_courses, electives, blocked | must_slots, True


def _is_valid_subset(
    must_courses: list[Course],
    picked: list[Course],
    blocked_slots: set[str],
    min_credits: int,
    max_credits: int,
) -> bool:
    total_credits = sum(c.credits for c in must_courses)
    used_slots = {slot for c in must_courses for slot in c.slots}

    for course in picked:
        if course.enrolled >= course.capacity:
            return False
        course_slots = set(course.slots)
        if course_slots & blocked_slots or course_slots & used_slots:
            return False
        used_slots |= course_slots
        total_credits += course.credits

    return min_credits <= total_credits <= max_credits


def exhaustive_search(
    courses: dict[str, Course],
    must_codes: Iterable[str] = (),
    min_credits: int = 0,
    max_credits: int = 100,
    blocked_slots: Iterable[str] | None = None,
    timeout_seconds: float | None = None,
) -> SearchResult:

    start = time.perf_counter()
    must_courses, electives, initial_blocked, must_ok = _prepare_search_context(courses, must_codes, blocked_slots)
    if not must_ok:
        return SearchResult([], 1, time.perf_counter() - start, False)

    blocked = set(blocked_slots or ())
    must_codes_sorted = [c.code for c in must_courses]
    total_masks = 1 << len(electives)
    solutions: list[list[str]] = []
    visited = 0
    timed_out = False

    for mask in range(total_masks):
        visited += 2
        if (
            timeout_seconds is not None
            and (mask & _TIMEOUT_CHECK_MASK) == 0
            and (time.perf_counter() - start) >= timeout_seconds
        ):
            timed_out = True
            break

        picked = [electives[i] for i in range(len(electives)) if (mask >> i) & 1]
        if _is_valid_subset(must_courses, picked, blocked, min_credits, max_credits):
            combo = sorted(must_codes_sorted + [c.code for c in picked])
            solutions.append(combo)

    visited = max(1, visited - 1)

    return SearchResult(solutions, visited, time.perf_counter() - start, timed_out)


def backtracking_search(
    courses: dict[str, Course],
    must_codes: Iterable[str] = (),
    min_credits: int = 0,
    max_credits: int = 100,
    blocked_slots: Iterable[str] | None = None,
    timeout_seconds: float | None = None,
) -> SearchResult:

    start = time.perf_counter()
    must_courses, electives, used_slots, must_ok = _prepare_search_context(courses, must_codes, blocked_slots)
    if not must_ok:
        return SearchResult([], 1, time.perf_counter() - start, False)

    eligible = [c for c in electives if c.enrolled < c.capacity and not (set(c.slots) & used_slots)]
    n = len(eligible)
    suffix_credits = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix_credits[i] = suffix_credits[i + 1] + eligible[i].credits

    base_credits = sum(c.credits for c in must_courses)
    base_codes = [c.code for c in must_courses]
    solutions: list[list[str]] = []
    chosen: list[str] = []
    occupied = set(used_slots)
    visited = 0
    timed_out = False

    def dfs(index: int, current_credits: int) -> None:
        nonlocal visited, timed_out
        if timed_out:
            return
        visited += 1
        if (
            timeout_seconds is not None
            and (visited & _TIMEOUT_CHECK_MASK) == 0
            and (time.perf_counter() - start) >= timeout_seconds
        ):
            timed_out = True
            return

        if current_credits > max_credits:
            return
        if current_credits + suffix_credits[index] < min_credits:
            return
        if index == n:
            if min_credits <= current_credits <= max_credits:
                solutions.append(sorted(base_codes + chosen))
            return

        course = eligible[index]
        course_slots = set(course.slots)
        if not (course_slots & occupied) and current_credits + course.credits <= max_credits:
            occupied.update(course_slots)
            chosen.append(course.code)
            dfs(index + 1, current_credits + course.credits)
            chosen.pop()
            occupied.difference_update(course_slots)

        dfs(index + 1, current_credits)

    dfs(0, base_credits)
    return SearchResult(solutions, visited, time.perf_counter() - start, timed_out)
