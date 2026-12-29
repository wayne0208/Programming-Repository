import pytest

from datamodel import Course
from f9_graph import (
    bfs_shortest_hops,
    build_campus_graph,
    build_default_campus_graph,
    check_schedule_travel_feasibility,
    dijkstra_shortest_path,
    travel_minutes,
)


def test_default_campus_graph_meets_minimum_size() -> None:
    graph = build_default_campus_graph()
    unique_edges = {
        tuple(sorted((src, dst)))
        for src, neighbors in graph.items()
        for dst in neighbors
    }
    assert len(graph) >= 10
    assert len(unique_edges) >= 15


def test_bfs_and_dijkstra_distinguish_hops_from_walking_time() -> None:
    edges = [
        ("A", "D", 12),
        ("A", "B", 2),
        ("B", "C", 2),
        ("C", "D", 2),
    ]
    graph = build_campus_graph(edges)

    assert bfs_shortest_hops(graph, "A", "D") == ["A", "D"]

    path, minutes = dijkstra_shortest_path(graph, "A", "D")
    assert path == ["A", "B", "C", "D"]
    assert minutes == 6
    assert travel_minutes(graph, "A", "D") == 6


def test_same_building_and_unreachable_nodes() -> None:
    graph = build_campus_graph([("A", "B", 4)], extra_nodes=["ISOLATED"])

    assert bfs_shortest_hops(graph, "A", "A") == ["A"]
    assert dijkstra_shortest_path(graph, "A", "A") == (["A"], 0)
    assert travel_minutes(graph, "A", "A") == 0

    assert bfs_shortest_hops(graph, "A", "ISOLATED") == []
    assert dijkstra_shortest_path(graph, "A", "ISOLATED") == ([], None)
    assert travel_minutes(graph, "A", "ISOLATED") is None


def test_rejects_negative_edge_weight() -> None:

    with pytest.raises(ValueError):
        build_campus_graph([("A", "B", -3)])


def test_schedule_travel_feasibility_flags_insufficient_break() -> None:

    graph = build_campus_graph([("BLDG_A", "BLDG_B", 15), ("BLDG_B", "BLDG_C", 5)])
    room_to_building = {"R101": "BLDG_A", "R201": "BLDG_B", "R301": "BLDG_C"}
    courses = [
        Course("C1", "第一堂", 2, "必修", "王師", 30, 10, "R101", ["1-1"]),
        Course("C2", "第二堂", 2, "選修", "李師", 30, 10, "R201", ["1-2"]),
    ]

    result = check_schedule_travel_feasibility(
        courses,
        graph,
        room_to_building=room_to_building,
        break_minutes=10,
    )
    assert result["feasible"] is False
    assert len(result["violations"]) == 1
    assert result["violations"][0]["required_minutes"] == 15
    assert result["violations"][0]["available_minutes"] == 10

    feasible_courses = [
        Course("C2", "第二堂", 2, "選修", "李師", 30, 10, "R201", ["1-2"]),
        Course("C3", "第三堂", 2, "選修", "陳師", 30, 10, "R301", ["1-3"]),
    ]
    ok_result = check_schedule_travel_feasibility(
        feasible_courses,
        graph,
        room_to_building=room_to_building,
        break_minutes=10,
    )
    assert ok_result["feasible"] is True
    assert ok_result["violations"] == []

