"""Deterministic mutation tests for flake-chaos-gate."""
from __future__ import annotations

from flake_chaos_gate import analyze_flake_outcomes_raw, generate_chaos_schedule_raw


def test_mutation_seed_changes_schedule() -> None:
    s1 = generate_chaos_schedule_raw(["a", "b", "c", "d", "e"], rounds=3, seed=1)
    s2 = generate_chaos_schedule_raw(["a", "b", "c", "d", "e"], rounds=3, seed=2)
    assert s1["schedule"] != s2["schedule"]


def test_mutation_flip_one_run_triggers_flaky_count() -> None:
    clean = [
        {"test_id": "t1", "passed": True, "order_index": 0, "jitter_ms": 0.0},
        {"test_id": "t1", "passed": True, "order_index": 1, "jitter_ms": 0.0},
    ]
    flaky = [
        {"test_id": "t1", "passed": True, "order_index": 0, "jitter_ms": 0.0},
        {"test_id": "t1", "passed": False, "order_index": 3, "jitter_ms": 0.0},
    ]
    assert analyze_flake_outcomes_raw(clean)["flaky_count"] == 0
    assert analyze_flake_outcomes_raw(flaky)["flaky_count"] == 1
