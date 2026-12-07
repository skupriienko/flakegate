# flake-chaos-gate

[![CI](https://github.com/skupriienko/flake-chaos-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/flake-chaos-gate/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg) ![Safe Rust](https://img.shields.io/badge/rust-%23!%5Bforbid(unsafe__code)%5D-orange.svg) ![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-brightgreen.svg) ![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) [![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

Zero-dependency SplitMix64 flaky-test chaos scheduler, sys.settrace post-mortem flight recorder, Markdown doc-tester, Popperian assertion auditor, and cold-recovery canary gate.

## Why It Exists

Order-dependent tests, stale Markdown snippets, and vacuous assertions pass standard CI until production breaks. `flake-chaos-gate` injects deterministic chaos into test execution and verifies assertion falsifiability.

## First-Principles Architecture

- **SplitMix64 Chaos Scheduler (`rust_core` / `flake_chaos_core`)**: Generates deterministic shuffled test schedules (`generate_chaos_schedule_raw`) and analyzes multi-run `RunOutcome` matrices (`analyze_flake_outcomes_raw`).
- **Blackbox Flight Recorder (`blackbox.py`)**: Zero-overhead `sys.settrace` ring-buffer (`BlackboxFlightRecorder`) capturing execution state before test crashes.
- **Sandboxed Markdown Doctester (`doctester.py`)**: Extracts and executes fenced `python` and `json` blocks from documentation (`extract_fenced_blocks`, `run_markdown_doctest`).
- **Popperian Assertion Auditor (`popper_audit.py`)**: Detects tautological tests (`audit_popper_falsifiers`), generates adversarial vectors (`synthesize_adversarial_vectors`), and runs cold-recovery sleeper canaries (`run_sleeper_canaries`).

## Installation

```bash
pip install "git+https://github.com/skupriienko/flake-chaos-gate.git"

# Optional: build the Pure Safe Rust acceleration worker
cargo build --release --manifest-path rust/Cargo.toml
```

## CLI Quickstart

Available subcommands: `adversarial-vectors`, `analyze-runs`, `benchmark`, `blackbox-demo`, `chaos-plan`, `doc-test`, `mcp`, `popper-audit`, `verify-license`

```bash
flake-chaos-gate --help
flake-chaos-gate chaos-plan --help
```

## Python API Quickstart

```python
from flake_chaos_gate import generate_chaos_schedule_raw

plan = generate_chaos_schedule_raw({"tests": ["test_a", "test_b", "test_c"], "seed": 42, "rounds": 3})
print(plan)
```

## MCP Server Configuration

Expose this toolkit over stdio JSON-RPC 2.0 (`MCP 2026-07-28`) via `flake-chaos-gate-mcp`.

Available MCP tools: `flake_chaos_schedule`, `flake_analyze_outcomes`, `flake_doctest_markdown`, `flake_popper_audit`, `flake_adversarial_vectors`, `flake_canary_check`, `flake_benchmark`

```json
{
  "mcpServers": {
    "flake-chaos-gate": {
      "command": "flake-chaos-gate-mcp",
      "args": []
    }
  }
}
```

## License

Licensed under **Apache-2.0** for open-source and Community Seed use (free for organizations with `<200` employees and `<$10M` annual revenue). See [LICENSE](LICENSE) and [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md) for commercial SLA and enterprise licensing terms.
