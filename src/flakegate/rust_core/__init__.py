"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'flake-chaos-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend {backend!r}")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def generate_chaos_schedule_raw(
    test_ids: Sequence[str],
    *,
    rounds: int = 5,
    seed: int = 42,
    backend: str = "auto",
) -> dict[str, Any]:
    norm = [str(t) for t in test_ids]
    res = _dispatch(
        "generate_chaos_schedule", {"test_ids": norm, "rounds": rounds, "seed": seed}, backend
    )
    return (
        res if res is not None else fallback.generate_chaos_schedule(norm, rounds=rounds, seed=seed)
    )


def analyze_flake_outcomes_raw(
    runs: Sequence[Mapping[str, Any]], *, backend: str = "auto"
) -> dict[str, Any]:
    norm = [dict(r) for r in runs]
    res = _dispatch("analyze_flake_outcomes", {"runs": norm}, backend)
    return res if res is not None else fallback.analyze_flake_outcomes(norm)


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    iters = max(1, min(int(iterations), 5000))
    test_ids = ["test_a", "test_b", "test_c", "test_d", "test_e"]
    runs = [
        {"test_id": "test_a", "passed": True, "order_index": 0, "jitter_ms": 1.0},
        {"test_id": "test_a", "passed": False, "order_index": 0, "jitter_ms": 18.0},
    ]

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.generate_chaos_schedule(test_ids, rounds=5, seed=42)
        fallback.analyze_flake_outcomes(runs)
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        r_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(r_iters):
            generate_chaos_schedule_raw(test_ids, rounds=5, seed=42, backend="rust")
            analyze_flake_outcomes_raw(runs, backend="rust")
        rust_us = ((time.perf_counter() - t1) / r_iters) * 1_000_000.0

    speedup = round(py_us / rust_us, 2) if (rust_us is not None and rust_us > 0) else None
    return {
        "ok": True,
        "iterations": iters,
        "rust_available": rust_avail,
        "rust_forbid_unsafe": True,
        "backend_active": "rust" if rust_avail else "python",
        "python_us_per_call": round(py_us, 2),
        "rust_us_per_call": round(rust_us, 2) if rust_us is not None else None,
        "speedup": speedup,
    }
