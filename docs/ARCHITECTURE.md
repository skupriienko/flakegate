# flakegate — Architecture

## 1. Architectural Overview

`flakegate` (`v1.0.2`) is a zero-runtime-dependency flaky-test detector, chaos-order scheduler, post-mortem `sys.settrace` flight recorder, and Markdown doctest / Popperian falsifiability auditor. It pairs a typed Python 3.10+ control plane (`src/flakegate/`) with an optional Pure Safe Rust core (`flake_chaos_core`, `#![forbid(unsafe_code)]`) providing exact-parity SplitMix64 schedule permutation and Wilson/root-cause classification.

## 2. Dual-Plane Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                         CONTROL PLANE (Python 3.10+)                        |
|                                                                             |
|  Test IDs / Outcomes  |  Failing Callable  |  Markdown README / Docs        |
|                                     |                                       |
|                                     v                                       |
|  [license_guard.py]  Apache-2.0 / Community Seed / Commercial check         |
|  [models.py]         Typed dataclasses for schedules, outcomes & logs       |
|                                     |                                       |
|         +---------------------------+---------------------------+           |
|         v                           v                           v           |
|  [rust_core /               [blackbox.py]                [doctester.py]     |
|   flake_chaos_core]         BlackboxFlightRecorder       & [popper_audit.py]|
|  SplitMix64 chaos order     Bounded sys.settrace         Fenced Markdown    |
|  & Wilson / root-cause      ring-buffer snapshots        runner + canary +  |
|  classifier (safe Rust)     on exception                 falsifiability     |
|         |                           |                           |           |
|         +---------------------------+---------------------------+           |
|                                     v                                       |
|  [cli.py]  flakegate (alias: flake-chaos-gate)  |  [mcp_server.py]          |
|            generate / analyze / benchmark       |  stdio JSON-RPC 2.0       |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/flakegate/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `__init__.py` | Public SDK (`generate_chaos_schedule_raw`, `analyze_flake_outcomes_raw`) | Typed (`py.typed`), clean public API |
| `models.py` | Typed dataclasses for schedules, classifications, and traces | JSON-serializable structured schemas |
| `rust_core/` | `flake_chaos_core` SplitMix64 scheduler & Wilson classifier | `#![forbid(unsafe_code)]` with exact Python fallback |
| `blackbox.py` | `BlackboxFlightRecorder` bounded `sys.settrace` ring buffer | Captures pre-crash state only for diagnostic runs |
| `doctester.py` | Fenced Markdown Python block runner & sleeper canary checks | Verifies README examples stay runnable |
| `popper_audit.py` | Popperian falsifiability auditor for test assertions | Flags weak/unfalsifiable checks |
| `license_guard.py` | Dual-license check (Apache-2.0 / Community Seed / Commercial) | Offline deterministic check |
| `cli.py` | CLI entrypoint (`flakegate` + legacy alias `flake-chaos-gate`) | Deterministic exit codes & benchmark mode |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`flakegate-mcp`) | Bounded stdio framing; no stdout log leakage |

## 4. Core Capabilities

1. **SplitMix64 Chaos Scheduling**: Generates deterministic, seed-reproducible test-order permutations (`rounds`, `seed`) to surface hidden state leaks between tests.
2. **Wilson & Root-Cause Classification**: Uses statistical Wilson score intervals and outcome transitions to separate order-dependent state leaks from timing races.
3. **`sys.settrace` Blackbox Flight Recorder**: Maintains a bounded ring buffer of execution frames/events dumped on exception for fast post-mortem diagnosis.
4. **Markdown Doctester & Popper Audit**: Executes fenced Python blocks in docs, runs sleeper canary checks, and audits assertions for falsifiability.

## 5. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` — runs on Python 3.10+ stdlib.
2. **1:1 Rust/Python Parity**: `flake_chaos_core` and the pure-Python fallback emit identical SplitMix64 schedules and root-cause classifications.
3. **Bounded Memory in Tracing**: `BlackboxFlightRecorder` uses a fixed-size ring buffer so long test runs cannot leak memory.
4. **Deterministic Seeds**: Identical `(test_ids, rounds, seed)` always produces the same schedule order.

## 6. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | `BlackboxFlightRecorder` enabled in prod | `sys.settrace` latency overhead on hot path | 7 | 2 | 1 | 14 | Explicit non-goal under `When NOT to Use` |
| F2 | Rust worker binary not built | Native acceleration skipped | 3 | 4 | 1 | 12 | Automatic fallback to exact-parity pure Python |
| F3 | Small sample size skews flake rate | False-positive quarantine | 6 | 3 | 2 | 36 | Wilson score lower bound avoids naive percentage cutoffs |
| F4 | Unbounded crash trace buffer | High RAM usage on long test suites | 6 | 2 | 1 | 12 | Bounded ring buffer in `blackbox.py` |
| F5 | Drifted fenced code in README | Broken onboarding snippets | 5 | 4 | 1 | 20 | `doctester.py` verifies fenced Python blocks |
| F6 | Non-reproducible random seed | Cannot replay order-dependent failure | 7 | 2 | 1 | 14 | Explicit SplitMix64 `seed` parameter in scheduler |

## 7. CLI & MCP Integration Surface

- **CLI**: `flakegate --help`, `flakegate benchmark` (and legacy alias `flake-chaos-gate`).
- **Python SDK**: `generate_chaos_schedule_raw(test_ids, rounds=3, seed=42)` and `analyze_flake_outcomes_raw(...)`.
- **MCP Server**: `flakegate-mcp` over stdio JSON-RPC 2.0 for CI/testing agents.

## 8. Verification & Quality Gates

- **Test Suite**: `pytest -W error` (with Hypothesis property-based tests)
- **Lint & Typing**: `ruff check` and `mypy`
- **Optional Rust Build**: `cargo build --manifest-path rust/Cargo.toml --release`
- **Runnable Example**: `examples/quickstart.py`
- **Related Docs**: `docs/spec.md`, `docs/COMPETITIVE_RESEARCH.md`

## 9. Scope Boundaries

`flakegate` is **not** a replacement for `pytest` test discovery or fixture management, and `BlackboxFlightRecorder` should never be attached to latency-critical production request paths.

## 10. Glossary

- **SplitMix64**: Fast, deterministic 64-bit PRNG used for reproducible chaos schedules.
- **Wilson Score Interval**: Binomial proportion confidence interval accurate for small samples and rare flake rates.
- **`sys.settrace`**: Python interpreter tracing hook used inside diagnostic test runs.
- **Order-Dependent Flake**: Test whose outcome changes depending on which tests ran before it.

*Verified for `flakegate` `v1.0.2` (`Apache-2.0` + Community Seed).*

## 11. Operational Notes

- Run `flakegate benchmark` to compare Pure Safe Rust worker vs pure-Python fallback throughput.
- Pass `--seed` explicitly so chaos-order failures can be reproduced deterministically on any developer machine.
- Use `flakegate-mcp` over stdio JSON-RPC 2.0 for agentic flaky-test triage.

## 12. Related Specifications

- Technical specification: `docs/spec.md`
- Competitive comparison: `docs/COMPETITIVE_RESEARCH.md`
- Dual license terms: `LICENSE` and `LICENSE-COMMERCIAL.md`
