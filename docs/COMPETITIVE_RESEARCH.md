# flakegate — Competitive Research

## Executive Summary

Flaky-test tooling splits into **in-process retry plugins** (**`pytest-flaky`**, Playwright/Jest retries) that mask intermittent failures without diagnosing root cause, and **hosted CI analytics/quarantine platforms** (**Trunk Flaky Tests**, **Buildkite Test Engine**, **BuildPulse**, **Datadog CI Visibility**, **Gradle Develocity**).

`flakegate` (`v1.0.2`) occupies the **zero-dependency, deterministic diagnosis niche**: it generates seed-reproducible SplitMix64 chaos schedules to *expose* order-dependent tests, classifies root causes using Wilson score statistics in Pure Safe Rust, records bounded `sys.settrace` flight logs on crash, and verifies Markdown doctests—all locally without uploading JUnit XML to external services.

## Key Research Findings

1. **Practical Flaky Test Prediction Without Heavy Reruns**: *Gruber et al.* (arXiv:2302.09330) demonstrated predicting flakiness from test outcomes, durations, and code-evolution history without expensive repeated CI reruns (https://arxiv.org/abs/2302.09330).
2. **Root-Cause Categorization Moves Beyond Binary Detection**: *FlaKat* (arXiv:2403.01003) and *FlakyFix* (arXiv:2307.00012) shift focus from "is it flaky?" to classifying *why* (state leak, async wait, timing race, environment) (https://arxiv.org/abs/2403.01003, https://arxiv.org/abs/2307.00012).
3. **Wilson Score Intervals Beat Naive Failure Percentages**: For rare flaky failures (e.g., 99% pass rate), the standard Wald interval behaves poorly; Wilson score bounds prevent false positives on small CI sample sizes.
4. **Retry Plugins Mask Symptoms Rather Than Fixing Coupling**: **`pytest-flaky`** reruns failed tests inline to green up builds, but cannot permute execution order to expose shared-state leaks or record pre-crash `sys.settrace` frames.
5. **Hosted Quarantine Platforms Target Team-Scale CI Telemetry**: **Trunk Flaky Tests**, **Buildkite Test Engine**, **BuildPulse**, and **Datadog CI Visibility** ingest JUnit XML across commits to auto-quarantine flaky tests and route alerts to code owners (https://trunk.io/products/flaky-tests, https://buildkite.com/platform/test-engine, https://buildpulse.io/, https://www.datadoghq.com/product/ci-cd-monitoring/ci-visibility/).
6. **Build-System Reliability Suites Focus on JVM/Gradle**: **Gradle Develocity** provides failure analytics and retry classification tailored primarily to enterprise Java/Gradle/Maven builds (https://gradle.com/develocity/).

## Competitor Profiles

### 1. `pytest-flaky` (OSS)
- **Category**: Open-source `pytest` rerun plugin (https://github.com/box/flaky).
- **Strengths**: Drop-in `@pytest.mark.flaky(rerun=5)` decorator for immediately retrying intermittent failures.
- **Limitations**: Masks flakiness rather than exposing order-dependent state leaks; no SplitMix64 chaos scheduling, no `sys.settrace` flight recorder, and no Markdown doctester.

### 2. Trunk Flaky Tests
- **Category**: Hosted CI flaky-test detection and automatic quarantine service (https://trunk.io/products/flaky-tests).
- **Strengths**: Ingests JUnit XML from pytest/Jest/etc., detects pass/fail discrepancies across identical commits, and automatically quarantines flaky tests out of merge-blocking paths.
- **Limitations**: Requires uploading CI test reports to a hosted platform; no local chaos scheduler or `sys.settrace` crash recorder.

### 3. Buildkite Test Engine
- **Category**: Enterprise test management & flake analytics layer for Buildkite (https://buildkite.com/platform/test-engine).
- **Strengths**: State-flip detection on default branches, team ownership routing, quarantine workflows (`bktest`), and intelligent test splitting.
- **Limitations**: Tied to Buildkite's commercial CI ecosystem rather than a zero-dependency local Python library and MCP server.

### 4. Datadog CI Visibility
- **Category**: Commercial CI/CD observability platform (https://www.datadoghq.com/product/ci-cd-monitoring/ci-visibility/).
- **Strengths**: Tracks first/last flaked dates, "New Flaky" facets per commit, and integrates with Test Impact Analysis.
- **Limitations**: Commercial observability platform requiring Datadog agents/accounts; overkill for lightweight offline test diagnostics.

### 5. BuildPulse
- **Category**: CI-agnostic flaky test tracking & quarantine service (https://buildpulse.io/).
- **Strengths**: JUnit XML ingestion, impact ranking by wasted CI minutes, automatic threshold quarantine, and Jira integration.
- **Limitations**: External hosted service; does not permute execution order or capture local `sys.settrace` flight logs.

### 6. Gradle Develocity (formerly Gradle Enterprise)
- **Category**: Enterprise build & test reliability platform (https://gradle.com/develocity/).
- **Strengths**: Deep historical failure analytics and retry classification across Java/Gradle/Maven monorepos.
- **Limitations**: JVM-ecosystem focus and commercial enterprise licensing.

## Multi-Dimensional Comparison Matrix

| Dimension | `flakegate` | `pytest-flaky` | Trunk Flaky | Buildkite Test Engine | Datadog CI Vis. | BuildPulse |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Job** | Chaos order, Wilson & trace | Inline test retries | Auto-quarantine | CI test mgmt & split | Observability | Impact & quarantine |
| **SplitMix64 Chaos Schedule** | Built-in + Safe Rust | No | No | No | No | No |
| **Wilson / Root-Cause Classify** | Built-in | No | Cross-run | State-flip | Flake facets | History trends |
| **`sys.settrace` Flight Recorder** | Built-in (`blackbox.py`) | No | No | No | No | No |
| **Markdown Doctest + Popper** | Built-in | No | No | No | No | No |
| **Auto-Quarantine Workflow** | No (classifier only) | No (retries) | Yes | Yes | Dashboards | Yes |
| **Runtime Dependencies** | `0` (pure stdlib) | `pytest` plugin | Cloud platform | Buildkite | Datadog | Hosted |
| **Stdio MCP Server** | Built-in (`flakegate-mcp`) | None | None | None | None | None |
| **Offline / Zero Egress** | Yes (100% local) | Yes | No (upload) | No (cloud) | No (cloud) | No (upload) |
| **License / Cost** | Apache-2.0 / Comm. | Apache-2.0 | Freemium / Paid | Commercial | Commercial | Commercial |

## Architectural Differentiators

- **Proactive Exposure vs. Passive Retries**: Deterministically permutes test order via SplitMix64 to *reproduce* hidden coupling instead of hiding it behind retries.
- **Post-Mortem Context**: Bounded `sys.settrace` ring buffer captures the exact execution trail immediately before an exception.
- **Zero-Dependency Portability**: Runs purely on Python 3.10+ stdlib with optional `#![forbid(unsafe_code)]` Rust acceleration.

## When Competitors Are Strictly Superior

- Choose **Trunk Flaky Tests** or **BuildPulse** when you want **automated PR quarantine** and Jira issue routing across team-wide JUnit XML history.
- Choose **Buildkite Test Engine** when running **enterprise Buildkite pipelines** that need test splitting and code-owner routing.
- Choose **Datadog CI Visibility** when consolidating **CI flake tracking, APM traces, and Test Impact Analysis** inside Datadog.
- Choose **Gradle Develocity** for **Java/Gradle/Maven** enterprise monorepo build reliability.
- Choose **`pytest-flaky`** for a **one-line retry decorator** while you investigate a known transient network test.

## Evaluation Methodology

Each tool was evaluated on documented upstream capabilities: chaos scheduling, statistical classification, quarantine workflows, post-mortem tracing, and runtime footprint. No synthetic latency benchmarks against external hosted platforms are claimed.

## Deep-Dive Trade-Offs: Exposure vs. Quarantine

1. **Finding Root Causes vs. Protecting Merge Velocity**: `flakegate` exposes order-dependent state leaks and captures crash traces; hosted platforms protect merge queues by quarantining known flakes.
2. **Offline Diagnostics vs. Historical Warehouses**: Use `flakegate` locally in CI/agent loops without uploading test logs.

## Maintenance & Update Cadence

- **Quarterly**: Re-verify upstream links and features for `pytest-flaky`, Trunk, Buildkite, Datadog CI Visibility, BuildPulse, and Develocity.
- **Per Release**: Re-run `pytest -q --repos flakegate` alongside `pytest -W error`.

## Frequently Asked Questions (FAQ)

**Q: Should I use `BlackboxFlightRecorder` in production?**
No. `sys.settrace` adds interpreter overhead intended strictly for test and diagnostic runs.

**Q: Does `flakegate` replace `pytest`?**
No. It complements `pytest` with chaos scheduling, Wilson classification, flight recording, and Markdown doctesting.

## Summary Recommendation

- **Local Chaos Diagnosis, Flight Recording & Doctests**: Adopt `flakegate` (`pip install -e .`).
- **Team-Wide Quarantine & Dashboards**: Pair with **Trunk Flaky Tests**, **BuildPulse**, **Buildkite Test Engine**, or **Datadog CI Visibility**.

## Glossary

- **Flaky Test**: Test that passes and fails on the same commit without code changes.
- **Order-Dependent Flake**: Test whose result depends on prior tests polluting shared state.
- **Quarantine**: Isolating a known flaky test so it no longer blocks pull-request merges.

## Sources & References

1. *Practical Flaky Test Prediction* (Gruber et al., arXiv): https://arxiv.org/abs/2302.09330
2. *FlaKat: ML-Based Categorization for Flaky Tests* (arXiv): https://arxiv.org/abs/2403.01003
3. *FlakyFix* (arXiv): https://arxiv.org/abs/2307.00012
4. Trunk Flaky Tests: https://trunk.io/products/flaky-tests
5. Buildkite Test Engine: https://buildkite.com/platform/test-engine
6. Datadog CI Visibility: https://www.datadoghq.com/product/ci-cd-monitoring/ci-visibility/
7. BuildPulse: https://buildpulse.io/
8. Gradle Develocity: https://gradle.com/develocity/

*Maintained in `skupriienko/flakegate` under Apache-2.0 + Community Seed.*

## Additional Notes

- **Reproducibility First**: Every SplitMix64 chaos schedule is seeded deterministically so CI failures replay identically locally.
- **Zero-Egress Posture**: No test names, stack traces, or JUnit XML leave the runner.
- **Complementary Ecosystem**: Run `flakegate` before quarantine to surface root-cause state leaks.

*Last verified against upstream documentation in 2026.*
