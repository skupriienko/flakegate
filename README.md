# flake-chaos-gate

> **Adversarial Pytest, SplitMix64 Flake Chaos Scheduler, Post-Mortem Flight Recorder, Markdown Doc-Tester & Popperian Assertion Gate.**

- **Version:** `1.0.0` · **License:** `Apache-2.0` + [`LICENSE-COMMERCIAL.md`](LICENSE-COMMERCIAL.md) (Community Seed Free `<200` employees; `$119/mo` Org)
- **Runtime Dependencies:** `0` (`Python >=3.10` stdlib + `#![forbid(unsafe_code)]` Pure Safe Rust worker `flake-chaos-worker`)
- **MCP Protocol:** `2026-07-28` (`flake-chaos-gate-mcp`, 8 tools, 4 MiB stdin guard)

## Quickstart

```bash
pip install -e .
flake-chaos-gate chaos-plan test_a test_b test_c --rounds 5 --seed 42
flake-chaos-gate doc-test README.md
```
