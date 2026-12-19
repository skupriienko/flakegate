"""Runnable quickstart for flakegate."""

from __future__ import annotations

from flakegate import (
    BlackboxFlightRecorder,
    analyze_flake_outcomes_raw,
    generate_chaos_schedule_raw,
)


def main() -> None:
    schedule = generate_chaos_schedule_raw(["t1", "t2", "t3", "t4"], rounds=3, seed=42)
    print("Chaos rounds:", schedule["rounds"])

    runs = [
        {"test_id": "t_order", "passed": True, "order_index": 0, "jitter_ms": 1.0},
        {"test_id": "t_order", "passed": False, "order_index": 4, "jitter_ms": 1.0},
        {"test_id": "t_race", "passed": True, "order_index": 1, "jitter_ms": 1.0},
        {"test_id": "t_race", "passed": False, "order_index": 1, "jitter_ms": 20.0},
    ]
    report = analyze_flake_outcomes_raw(runs)
    print("Flaky count:", report["flaky_count"])

    rec = BlackboxFlightRecorder(max_events=16)

    def _fail(v: int) -> int:
        z = v + 1
        raise ValueError(f"bad {z}")

    try:
        rec.run(_fail, 9)
    except ValueError:
        assert rec.autopsy is not None
        print("Captured autopsy:", rec.autopsy["exception_type"], rec.autopsy["captured_events"])


if __name__ == "__main__":
    main()
