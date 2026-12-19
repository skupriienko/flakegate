"""Popperian assertion falsifier auditor, adversarial vector generator, and sleeper canaries."""

from __future__ import annotations

import ast
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any


def audit_popper_falsifiers(test_file: Path) -> dict[str, Any]:
    """Audit a Python test file for assertion-free tests, tautologies, and negative-path coverage."""
    tree = ast.parse(test_file.read_text(encoding="utf-8"))
    test_count = 0
    weak_tests: list[dict[str, Any]] = []
    has_raises = "raises" in test_file.read_text(encoding="utf-8")

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(
            "test_"
        ):
            test_count += 1
            asserts = [n for n in ast.walk(node) if isinstance(n, ast.Assert)]
            tautology = any(
                isinstance(a.test, ast.Constant) and a.test.value is True for a in asserts
            )
            calls_raises = any(
                isinstance(n, ast.Attribute) and n.attr == "raises" for n in ast.walk(node)
            )
            if not asserts and not calls_raises:
                weak_tests.append(
                    {"name": node.name, "line": node.lineno, "issue": "no_assertions"}
                )
            elif tautology:
                weak_tests.append(
                    {"name": node.name, "line": node.lineno, "issue": "tautological_assert_true"}
                )

    return {
        "file": str(test_file),
        "test_count": test_count,
        "has_negative_raises": has_raises,
        "weak_count": len(weak_tests),
        "weak_tests": weak_tests,
        "ok": len(weak_tests) == 0,
    }


def synthesize_adversarial_vectors(param_types: Mapping[str, str]) -> dict[str, list[Any]]:
    """Generate deterministic boundary/adversarial test vectors from type names."""
    vectors: dict[str, list[Any]] = {}
    for name, typ in param_types.items():
        t = typ.strip().lower()
        if t in {"int", "integer"}:
            vectors[name] = [0, -1, 1, -2147483648, 2147483647]
        elif t in {"float", "number"}:
            vectors[name] = [0.0, -0.0, -1.0, 1e-12, 1e12]
        elif t in {"str", "string"}:
            vectors[name] = ["", "   ", "\x00", "a" * 512, "'; DROP TABLE t;--"]
        elif t in {"list", "array"}:
            vectors[name] = [[], [None], list(range(50))]
        else:
            vectors[name] = [None, "", 0]
    return vectors


def run_sleeper_canaries(checks: Sequence[tuple[str, Callable[[], bool]]]) -> dict[str, Any]:
    """Execute non-destructive cold-recovery canary probes (Sleeper Agent)."""
    outcomes: list[dict[str, Any]] = []
    failed = 0
    for name, probe in checks:
        try:
            ok = bool(probe())
            err = ""
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            ok = False
            err = str(exc)
        if not ok:
            failed += 1
        outcomes.append({"canary": name, "ok": ok, "error": err})
    return {"total": len(outcomes), "failed": failed, "ok": failed == 0, "canaries": outcomes}
