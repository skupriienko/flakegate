# flakegate Specification

## Scope
`flakegate` detects order-dependent and timing-sensitive flaky tests, records `sys.settrace` post-mortem flight logs on failure, executes fenced Python blocks in Markdown documentation, and audits test suites with Popperian falsification checks.

## Components
1. **SplitMix64 Chaos Scheduler (`rust_core` / `flake_chaos_core`)**: Generates deterministic shuffled test execution schedules across seeds and rounds.
2. **Flake Root-Cause Classifier (`rust_core`)**: Classifies failures into `order_dependent_state_leak` vs `timing_sensitive_race` using Wilson intervals and order/jitter correlation.
3. **Blackbox Flight Recorder (`blackbox.py`)**: Ring-buffer `sys.settrace` flight recorder that captures local variables and call transitions prior to exceptions.
4. **Markdown Doctester & Popperian Auditor (`doctester.py`, `popper_audit.py`)**: Extracts/executes Python fenced blocks and checks assertion falsifiability.

## Interfaces
- **CLI**: `flakegate` (alias `flake-chaos-gate`).
- **MCP**: `flakegate-mcp` (alias `flake-chaos-gate-mcp`, stdio JSON-RPC 2.0, `2026-07-28`).
