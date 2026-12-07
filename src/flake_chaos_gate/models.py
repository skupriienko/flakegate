"""Typed data models for flake-chaos-gate."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class RunOutcome:
    """Single test execution record for flake root-cause classification."""

    test_id: str
    passed: bool
    order_index: int = 0
    jitter_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
