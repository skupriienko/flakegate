"""Command-line interface for flakegate (9 subcommands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .blackbox import BlackboxFlightRecorder
from .doctester import run_markdown_doctest
from .license_guard import verify_license_token
from .popper_audit import audit_popper_falsifiers, synthesize_adversarial_vectors
from .rust_core import (
    analyze_flake_outcomes_raw,
    benchmark_backends,
    generate_chaos_schedule_raw,
)


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="flakegate", description="SplitMix64 flake chaos & CI verification gate."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("chaos-plan", help="Generate deterministic SplitMix64 chaos schedule")
    p_plan.add_argument("test_ids", nargs="+")
    p_plan.add_argument("--rounds", type=int, default=5)
    p_plan.add_argument("--seed", type=int, default=42)

    p_ana = sub.add_parser("analyze-runs", help="Classify flaky tests from run outcomes JSON")
    p_ana.add_argument("input_json", type=Path)

    sub.add_parser("blackbox-demo", help="Demonstrate BlackboxFlightRecorder on failing call")

    p_doc = sub.add_parser(
        "doc-test", help="Validate/execute fenced python and json blocks in Markdown"
    )
    p_doc.add_argument("markdown_file", type=Path)
    p_doc.add_argument("--execute", action="store_true")

    p_pop = sub.add_parser(
        "popper-audit", help="Audit test file for assertion-free or tautological tests"
    )
    p_pop.add_argument("test_file", type=Path)

    p_adv = sub.add_parser(
        "adversarial-vectors", help="Synthesize boundary vectors from param:type specs"
    )
    p_adv.add_argument("specs", nargs="+", help="Pairs like count:int name:str")

    p_lic = sub.add_parser(
        "verify-license", help="Verify Community Seed or commercial license token"
    )
    p_lic.add_argument("--token", default=None)

    p_bench = sub.add_parser("benchmark", help="Benchmark Python fallback vs Pure Safe Rust worker")
    p_bench.add_argument("--iterations", type=int, default=200)

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server (2026-07-28)")

    args = parser.parse_args(argv)
    if args.command == "chaos-plan":
        _emit(generate_chaos_schedule_raw(args.test_ids, rounds=args.rounds, seed=args.seed))
        return 0
    if args.command == "analyze-runs":
        raw = json.loads(args.input_json.read_text(encoding="utf-8"))
        runs = raw["runs"] if isinstance(raw, dict) else raw
        _emit(analyze_flake_outcomes_raw(runs))
        return 0
    if args.command == "blackbox-demo":
        rec = BlackboxFlightRecorder()

        def _boom(x: int) -> int:
            y = x * 2
            raise RuntimeError(f"boom at {y}")

        try:
            rec.run(_boom, 21)
        except RuntimeError:
            _emit(rec.autopsy)
        return 0
    if args.command == "doc-test":
        res = run_markdown_doctest(args.markdown_file, execute_python=args.execute)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.command == "popper-audit":
        res = audit_popper_falsifiers(args.test_file)
        _emit(res)
        return 0 if res["ok"] else 1
    if args.command == "adversarial-vectors":
        mapping: dict[str, str] = {}
        for item in args.specs:
            k, _, v = item.partition(":")
            mapping[k] = v or "str"
        _emit(synthesize_adversarial_vectors(mapping))
        return 0
    if args.command == "verify-license":
        _emit(verify_license_token(args.token))
        return 0
    if args.command == "benchmark":
        _emit(benchmark_backends(args.iterations))
        return 0
    if args.command == "mcp":
        from .mcp_server import run_stdio_server

        run_stdio_server()
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
