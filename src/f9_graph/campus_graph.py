import heapq
from collections import deque
from collections.abc import Iterable, Mapping
from typing import Any

from datamodel import Course

# src = mapping.get(prev_course.room_id, prev_course.room_id)
PERIOD_ORDER = {
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "a": 10,
    "b": 11,
    "c": 12,
}

DEFAULT_CAMPUS_NODES = (
    "行政大樓",
    "圖書館",
    "共同科館",
    "一教",
    "二教",
    "三教",
    "四教",
    "綜科館",
    "科研大樓",
    "體育館",
)

DEFAULT_CAMPUS_EDGES = (
    ("行政大樓", "圖書館", 3),
    ("行政大樓", "一教", 4),
    ("行政大樓", "共同科館", 5),
    ("圖書館", "一教", 3),
    ("圖書館", "二教", 4),
    ("一教", "二教", 2),
    ("一教", "共同科館", 4),
    ("二教", "三教", 3),
    ("三教", "四教", 3),
    ("三教", "綜科館", 6),
    ("四教", "綜科館", 4),
    ("共同科館", "綜科館", 5),
    ("共同科館", "科研大樓", 7),
    ("綜科館", "科研大樓", 4),
    ("科研大樓", "體育館", 6),
    ("二教", "體育館", 15),
)


def build_campus_graph(
    edges: Iterable[tuple[str, str, int]],
    extra_nodes: Iterable[str] = (),
) -> dict[str, dict[str, int]]:

    graph: dict[str, dict[str, int]] = {}
    for node in extra_nodes:
        graph.setdefault(node, {})

    for src, dst, minutes in edges:
        if minutes < 0:
            raise ValueError(f"步行時間不得為負數: {src} -> {dst} ({minutes})")
        graph.setdefault(src, {})
        graph.setdefault(dst, {})
        if dst not in graph[src] or minutes < graph[src][dst]:
            graph[src][dst] = minutes
        if src not in graph[dst] or minutes < graph[dst][src]:
            graph[dst][src] = minutes
    return graph


def build_default_campus_graph() -> dict[str, dict[str, int]]:

    return build_campus_graph(DEFAULT_CAMPUS_EDGES, extra_nodes=DEFAULT_CAMPUS_NODES)


def bfs_shortest_hops(
    graph: Mapping[str, Mapping[str, int]],
    start: str,
    goal: str,
) -> list[str]:

    if start not in graph or goal not in graph:
        return []
    if start == goal:
        return [start]

    queue: deque[str] = deque([start])
    parent: dict[str, str | None] = {start: None}
    while queue:
        current = queue.popleft()
        for neighbor in sorted(graph[current]):
            if neighbor in parent:
                continue
            parent[neighbor] = current
            if neighbor == goal:
                path = [goal]
                node: str | None = current
                while node is not None:
                    path.append(node)
                    node = parent[node]
                path.reverse()
                return path
            queue.append(neighbor)
    return []


def dijkstra_shortest_path(
    graph: Mapping[str, Mapping[str, int]],
    start: str,
    goal: str,
) -> tuple[list[str], int | None]:

    if start not in graph or goal not in graph:
        return [], None
    if start == goal:
        return [start], 0

    distances: dict[str, int] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    heap: list[tuple[int, str]] = [(0, start)]

    while heap:
        cost, current = heapq.heappop(heap)
        if cost > distances.get(current, cost + 1):
            continue
        if current == goal:
            path = [goal]
            node = parent[goal]
            while node is not None:
                path.append(node)
                node = parent[node]
            path.reverse()
            return path, cost

        for neighbor, weight in sorted(graph[current].items()):
            next_cost = cost + weight
            if next_cost < distances.get(neighbor, next_cost + 1):
                distances[neighbor] = next_cost
                parent[neighbor] = current
                heapq.heappush(heap, (next_cost, neighbor))

    return [], None


def travel_minutes(
    graph: Mapping[str, Mapping[str, int]],
    start: str,
    goal: str,
) -> int | None:

    _, minutes = dijkstra_shortest_path(graph, start, goal)
    return minutes


def _parse_slot(slot: str) -> tuple[str, int] | None:
    parts = slot.split("-", maxsplit=1)
    if len(parts) != 2:
        return None
    day, period_token = parts
    order = PERIOD_ORDER.get(period_token.lower())
    if order is None:
        return None
    return day, order


def check_schedule_travel_feasibility(
    courses: Iterable[Course],
    graph: Mapping[str, Mapping[str, int]],
    room_to_building: Mapping[str, str] | None = None,
    break_minutes: int = 10,
) -> dict[str, Any]:

    mapping = room_to_building or {}
    by_day: dict[str, list[tuple[int, Course]]] = {}
    for course in courses:
        for slot in course.slots:
            parsed = _parse_slot(slot)
            if parsed is not None:
                day, order = parsed
                by_day.setdefault(day, []).append((order, course))

    violations: list[dict[str, Any]] = []
    for day in sorted(by_day):
        sessions = sorted(by_day[day], key=lambda item: (item[0], item[1].code))
        for idx in range(len(sessions) - 1):
            prev_order, prev_course = sessions[idx]
            next_order, next_course = sessions[idx + 1]
            if next_order != prev_order + 1 or prev_course.code == next_course.code:
                continue

            src = mapping.get(prev_course.room, prev_course.room)
            dst = mapping.get(next_course.room, next_course.room)
            required = travel_minutes(graph, src, dst)
            if required is None or required > break_minutes:
                violations.append(
                    {
                        "day": day,
                        "from_course": prev_course.code,
                        "to_course": next_course.code,
                        "from_building": src,
                        "to_building": dst,
                        "required_minutes": required,
                        "available_minutes": break_minutes,
                    }
                )

    return {"feasible": not violations, "violations": violations}
