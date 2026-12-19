"""Zero-dependency SplitMix64 flake chaos scheduler, flight recorder, Markdown doctester, and Popperian auditor."""

from __future__ import annotations

from .blackbox import BlackboxFlightRecorder
from .doctester import extract_fenced_blocks, run_markdown_doctest
from .license_guard import issue_offline_token, verify_license_token
from .models import RunOutcome
from .popper_audit import (
    audit_popper_falsifiers,
    run_sleeper_canaries,
    synthesize_adversarial_vectors,
)
from .rust_core import (
    analyze_flake_outcomes_raw,
    benchmark_backends,
    generate_chaos_schedule_raw,
    ping_raw,
    using_rust_backend,
)

__version__ = "1.0.2"

__all__ = [
    "BlackboxFlightRecorder",
    "RunOutcome",
    "__version__",
    "analyze_flake_outcomes_raw",
    "audit_popper_falsifiers",
    "benchmark_backends",
    "extract_fenced_blocks",
    "generate_chaos_schedule_raw",
    "issue_offline_token",
    "ping_raw",
    "run_markdown_doctest",
    "run_sleeper_canaries",
    "synthesize_adversarial_vectors",
    "using_rust_backend",
    "verify_license_token",
]
