from datamodel import Course
from f8_search import (
    SearchResult,
    backtracking_search,
    exhaustive_search,
    generate_candidate_courses,
)


def _canonical_solutions(result: SearchResult) -> set[tuple[str, ...]]:
    return {tuple(sorted(combo)) for combo in result.solutions}


def test_exhaustive_and_backtracking_match_on_8_courses() -> None:
    """T01 [一致性] 8 門候選課下，窮舉與回溯的可行解集合必須完全一致"""
    candidates = generate_candidate_courses(8)
    must_codes = ["C01"]
    blocked_slots = ["1-1"]

    brute = exhaustive_search(
        candidates,
        must_codes=must_codes,
        min_credits=6,
        max_credits=12,
        blocked_slots=blocked_slots,
    )
    backtrack = backtracking_search(
        candidates,
        must_codes=must_codes,
        min_credits=6,
        max_credits=12,
        blocked_slots=blocked_slots,
    )

    assert brute.timed_out is False
    assert backtrack.timed_out is False
    assert _canonical_solutions(brute) == _canonical_solutions(backtrack)
    assert len(brute.solutions) == len(backtrack.solutions)
    assert backtrack.visited_nodes <= brute.visited_nodes


def test_skips_full_courses_and_enforces_credit_bounds() -> None:
    """T02 [邊界] 額滿課程不得選入，且每組解學分都必須落在上下限內"""
    courses = {
        "M1": Course("M1", "必修一", 3, "必修", "王師", 30, 10, "R1", ["1-2"]),
        "FULL": Course("FULL", "額滿課", 3, "選修", "李師", 20, 20, "R2", ["2-2"]),
        "E1": Course("E1", "選修一", 3, "選修", "陳師", 30, 5, "R3", ["3-2"]),
    }

    brute = exhaustive_search(courses, must_codes=["M1"], min_credits=6, max_credits=6)
    backtrack = backtracking_search(courses, must_codes=["M1"], min_credits=6, max_credits=6)

    assert _canonical_solutions(brute) == {("E1", "M1")}
    assert _canonical_solutions(backtrack) == {("E1", "M1")}


def test_benchmark_scales_for_8_12_16_candidates() -> None:
    """T03 [效能] 8、12、16 門候選課皆能回傳節點數、耗時與可行解數量（含逾時保護）"""
    for size in (8, 12, 16):
        candidates = generate_candidate_courses(size)
        brute = exhaustive_search(
            candidates,
            must_codes=["C01"],
            min_credits=6,
            max_credits=12,
            timeout_seconds=5.0,
        )
        backtrack = backtracking_search(
            candidates,
            must_codes=["C01"],
            min_credits=6,
            max_credits=12,
            timeout_seconds=5.0,
        )

        assert backtrack.timed_out is False
        assert backtrack.elapsed_seconds >= 0.0
        assert backtrack.visited_nodes > 0
        if not brute.timed_out:
            assert _canonical_solutions(brute) == _canonical_solutions(backtrack)
            assert backtrack.visited_nodes <= brute.visited_nodes

