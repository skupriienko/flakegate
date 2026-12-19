"""Unit tests for flakegate."""

from __future__ import annotations

from pathlib import Path

import pytest

from flakegate import (
    BlackboxFlightRecorder,
    analyze_flake_outcomes_raw,
    audit_popper_falsifiers,
    generate_chaos_schedule_raw,
    issue_offline_token,
    ping_raw,
    run_markdown_doctest,
    run_sleeper_canaries,
    synthesize_adversarial_vectors,
    using_rust_backend,
    verify_license_token,
)


def test_rust_parity_and_flake_classification() -> None:
    assert using_rust_backend()
    assert ping_raw(backend="rust")["forbid_unsafe"] is True

    r_sched = generate_chaos_schedule_raw(
        ["t1", "t2", "t3", "t4"], rounds=4, seed=99, backend="rust"
    )
    p_sched = generate_chaos_schedule_raw(
        ["t1", "t2", "t3", "t4"], rounds=4, seed=99, backend="python"
    )
    assert r_sched == p_sched

    runs = [
        {"test_id": "t_order", "passed": True, "order_index": 0, "jitter_ms": 1.0},
        {"test_id": "t_order", "passed": False, "order_index": 4, "jitter_ms": 1.0},
        {"test_id": "t_race", "passed": True, "order_index": 1, "jitter_ms": 1.0},
        {"test_id": "t_race", "passed": False, "order_index": 1, "jitter_ms": 20.0},
    ]
    assert analyze_flake_outcomes_raw(runs, backend="rust") == analyze_flake_outcomes_raw(
        runs, backend="python"
    )
    res = analyze_flake_outcomes_raw(runs, backend="rust")
    assert res["flaky_count"] == 2
    by_id = {r["test_id"]: r for r in res["reports"]}
    assert by_id["t_order"]["classification"] == "order_dependent_state_leak"
    assert by_id["t_race"]["classification"] == "timing_sensitive_race"


def test_blackbox_doctest_and_popper(tmp_path: Path) -> None:
    rec = BlackboxFlightRecorder(max_events=32)

    def _fail(v: int) -> int:
        z = v + 1
        raise ValueError(f"bad {z}")

    with pytest.raises(ValueError):
        rec.run(_fail, 9)
    assert rec.autopsy is not None
    assert rec.autopsy["exception_type"] == "ValueError"

    md = tmp_path / "doc.md"
    md.write_text(
        '# Doc\n```python\nx = 1 + 1\nassert x == 2\n```\n```json\n{"ok": true}\n```\n',
        encoding="utf-8",
    )
    dt = run_markdown_doctest(md, execute_python=True)
    assert dt["ok"] is True
    assert dt["checked_blocks"] == 2

    weak_test = tmp_path / "test_weak.py"
    weak_test.write_text("def test_nothing():\n    x = 1\n", encoding="utf-8")
    audit = audit_popper_falsifiers(weak_test)
    assert audit["ok"] is False
    assert audit["weak_count"] == 1

    vecs = synthesize_adversarial_vectors({"n": "int", "s": "str"})
    assert 0 in vecs["n"] and "" in vecs["s"]
    assert run_sleeper_canaries([("ok", lambda: True)])["ok"] is True
    tok = issue_offline_token("acme", "org")
    assert verify_license_token(tok)["valid"] is True
