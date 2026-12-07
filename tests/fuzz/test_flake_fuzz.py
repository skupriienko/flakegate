"""Fuzz tests for flake-chaos-gate."""
from __future__ import annotations

import io

from flake_chaos_gate import analyze_flake_outcomes_raw, generate_chaos_schedule_raw
from flake_chaos_gate.mcp_server import MAX_STDIN_LINE_BYTES, run_stdio_server


def test_fuzz_empty_and_bad_runs() -> None:
    assert generate_chaos_schedule_raw([])["test_count"] == 0
    assert analyze_flake_outcomes_raw([])["test_count"] == 0
    assert analyze_flake_outcomes_raw([{"test_id": "", "passed": True}])["test_count"] == 0


def test_fuzz_mcp_4mib_guard() -> None:
    oversized = "y" * (MAX_STDIN_LINE_BYTES + 10) + "\n"
    stdin = io.StringIO(oversized + "{broken\n")
    stdout = io.StringIO()
    run_stdio_server(stdin, stdout)
    lines = stdout.getvalue().strip().splitlines()
    assert len(lines) == 2
    assert "4 MiB" in lines[0]
    assert "-32700" in lines[1]
