"""Pure-Python fallback implementation matching Pure Safe Rust worker parity."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

MASK64 = 0xFFFF_FFFF_FFFF_FFFF


def _round4(value: float) -> float:
    scale = 10_000.0
    rounded = math.floor(abs(value) * scale + 0.5) / scale
    if rounded == 0.0:
        return 0.0
    return -rounded if value < 0.0 else rounded


def _splitmix64(state: int) -> tuple[int, int]:
    state = (state + 0x9E37_79B9_7F4A_7C15) & MASK64
    z = state
    z = ((z ^ (z >> 30)) * 0xBF58_476D_1CE4_E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D0_49BB_1331_11EB) & MASK64
    return state, (z ^ (z >> 31)) & MASK64


def ping() -> dict[str, Any]:
    return {"worker": "flake-chaos-python-fallback", "version": "1.0.0", "forbid_unsafe": True}


def generate_chaos_schedule(
    test_ids: Sequence[str],
    *,
    rounds: int = 5,
    seed: int = 42,
) -> dict[str, Any]:
    base_tests = [str(t).strip() for t in test_ids if str(t).strip()]
    n_rounds = max(1, min(int(rounds), 200))
    state = int(seed) & MASK64
    schedule: list[dict[str, Any]] = []

    for r_idx in range(n_rounds):
        order = list(base_tests)
        if len(order) > 1:
            for i in range(len(order) - 1, 0, -1):
                state, rnd = _splitmix64(state)
                j = rnd % (i + 1)
                order[i], order[j] = order[j], order[i]
        state, r_seed_raw = _splitmix64(state)
        state, jit_raw = _splitmix64(state)
        state, fault_raw = _splitmix64(state)
        rng_seed = r_seed_raw & 0x7FFF_FFFF
        jitter_ms = jit_raw % 25
        fault_slot = (fault_raw % len(order)) if order else -1
        schedule.append(
            {
                "round": r_idx + 1,
                "rng_seed": rng_seed,
                "clock_jitter_ms": jitter_ms,
                "memento_mori_fault_index": fault_slot,
                "order": order,
            }
        )

    return {
        "seed": int(seed),
        "rounds": n_rounds,
        "test_count": len(base_tests),
        "schedule": schedule,
    }


def analyze_flake_outcomes(runs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    by_test: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "total": 0,
            "passed": 0,
            "fail_orders": [],
            "pass_orders": [],
            "fail_jitters": [],
            "pass_jitters": [],
        }
    )
    for item in runs:
        tid = str(item.get("test_id", "")).strip()
        if not tid:
            continue
        passed = bool(item.get("passed", False))
        order_idx = int(item.get("order_index", 0))
        jitter_ms = float(item.get("jitter_ms", 0.0))
        st = by_test[tid]
        st["total"] += 1
        if passed:
            st["passed"] += 1
            st["pass_orders"].append(order_idx)
            st["pass_jitters"].append(jitter_ms)
        else:
            st["fail_orders"].append(order_idx)
            st["fail_jitters"].append(jitter_ms)

    z = 1.96
    reports: list[dict[str, Any]] = []
    flaky_count = 0
    for tid in sorted(by_test):
        st = by_test[tid]
        n = float(st["total"])
        p = st["passed"] / n
        denom = 1.0 + (z * z) / n
        center = (p + (z * z) / (2.0 * n)) / denom
        half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
        ci_lo = min(max(center - half, 0.0), 1.0)
        ci_hi = min(max(center + half, 0.0), 1.0)

        if st["passed"] == st["total"]:
            cls = "deterministic_pass"
        elif st["passed"] == 0:
            cls = "deterministic_fail"
        else:
            flaky_count += 1
            avg_fail_ord = sum(st["fail_orders"]) / len(st["fail_orders"])
            avg_pass_ord = sum(st["pass_orders"]) / len(st["pass_orders"])
            avg_fail_jit = sum(st["fail_jitters"]) / len(st["fail_jitters"])
            avg_pass_jit = sum(st["pass_jitters"]) / len(st["pass_jitters"])
            if abs(avg_fail_ord - avg_pass_ord) >= 1.5:
                cls = "order_dependent_state_leak"
            elif abs(avg_fail_jit - avg_pass_jit) >= 5.0:
                cls = "timing_sensitive_race"
            else:
                cls = "intermittent_heisenbug"

        reports.append(
            {
                "test_id": tid,
                "total_runs": st["total"],
                "passed_runs": st["passed"],
                "pass_rate": _round4(p),
                "wilson_ci95_low": _round4(ci_lo),
                "wilson_ci95_high": _round4(ci_hi),
                "classification": cls,
            }
        )

    return {
        "test_count": len(reports),
        "flaky_count": flaky_count,
        "reports": reports,
    }
