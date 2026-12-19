"""Hypothesis property tests for flakegate."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from flakegate import analyze_flake_outcomes_raw, generate_chaos_schedule_raw


@given(st.integers(min_value=0, max_value=10_000), st.integers(min_value=1, max_value=10))
def test_schedule_preserves_test_multiset(seed: int, rounds: int) -> None:
    tests = ["t1", "t2", "t3", "t4"]
    sched = generate_chaos_schedule_raw(tests, rounds=rounds, seed=seed, backend="python")
    assert len(sched["schedule"]) == rounds
    for item in sched["schedule"]:
        assert sorted(item["order"]) == sorted(tests)


@given(st.integers(min_value=1, max_value=20), st.integers(min_value=0, max_value=20))
def test_wilson_bounds_valid(total: int, passed_raw: int) -> None:
    passed = min(total, passed_raw)
    runs = [
        {"test_id": "t", "passed": i < passed, "order_index": i, "jitter_ms": 0.0}
        for i in range(total)
    ]
    res = analyze_flake_outcomes_raw(runs, backend="python")
    rep = res["reports"][0]
    assert 0.0 <= rep["wilson_ci95_low"] <= rep["pass_rate"] <= rep["wilson_ci95_high"] <= 1.0
