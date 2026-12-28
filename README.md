# flakegate

![Version](https://img.shields.io/badge/version-1.0.1-blue.svg) [![CI](https://github.com/skupriienko/flakegate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/flakegate/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

Expose order-dependent flaky tests, capture `sys.settrace` post-mortem flight logs, and verify Markdown doctests before CI turns red — zero-dependency Python with a Pure Safe Rust core.

## The Problem

Tests that pass locally and fail randomly in CI waste hours of engineering time because standard runners hide test-order coupling, timing races, and pre-crash state. `flakegate` deterministically permutes execution order via SplitMix64, classifies root causes (state leak vs timing race), records ring-buffered `sys.settrace` flight logs on exception, and runs fenced Markdown doctests without adding runtime dependencies.

## Installation

```bash
pip install "git+https://github.com/skupriienko/flakegate.git"

# Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically)
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

Run `flakegate` via the CLI, Python API, or stdio MCP server below.


### CLI

```bash
flakegate --help
flakegate benchmark
```

Legacy alias `flake-chaos-gate` is also installed.

### Python API

```python
from flakegate import generate_chaos_schedule_raw, analyze_flake_outcomes_raw

schedule = generate_chaos_schedule_raw(["t1", "t2", "t3"], rounds=3, seed=42)
print(schedule["rounds"])
```

See [examples/quickstart.py](examples/quickstart.py) for a full runnable example.

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "flakegate": {
      "command": "flakegate-mcp",
      "args": []
    }
  }
}
```

## Competitive Comparison Matrix

| Capability | `flakegate` | `pytest-flaky` | Trunk Flaky Tests | Buildkite Test Engine | Datadog CI Visibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SplitMix64 chaos schedule | Built-in + Safe Rust | No | No | No | No |
| Wilson / root-cause classifier | Built-in (`rust_core/`) | No | Cross-run heuristic | State-flip heuristic | Flaky facets |
| `sys.settrace` flight recorder | Built-in (`blackbox.py`) | No | No | No | No |
| Markdown doctest + Popper audit | Built-in | No | No | No | No |
| Runtime dependencies | `0` (pure stdlib) | `pytest` plugin | Cloud service | Buildkite platform | Datadog platform |
| Stdio MCP server | Built-in (`flakegate-mcp`) | None | None | None | None |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for full profiles and verified citations.

## Technical Architecture & Specialist Reference

- **`rust_core/` (`flake_chaos_core`)**: SplitMix64 chaos scheduler and flaky-test Wilson/root-cause classifier in Pure Safe Rust (`#![forbid(unsafe_code)]`) with exact pure-Python fallback parity.
- **`blackbox.py`**: Bounded `sys.settrace` ring-buffer recorder for post-mortem exception inspection.
- **`doctester.py` & `popper_audit.py`**: Fenced Markdown Python block runner, sleeper canary checks, and Popperian falsifiability auditor.

## When NOT to Use

- Do not use `BlackboxFlightRecorder` in latency-critical production request paths; `sys.settrace` incurs interpreter tracing overhead intended for test and diagnostic runs.
- Do not use `flakegate` as a replacement for `pytest` test discovery and fixture management.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Dual-licensed under **Apache-2.0** for open-source and **Community Seed** usage (`< 200` employees and `< $10M` annual revenue), and a commercial license for larger organizations. See [LICENSE](LICENSE) and [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md) for details.
