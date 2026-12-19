"""Zero-overhead ring-buffer post-mortem flight recorder (pytest-blackbox)."""

from __future__ import annotations

import sys
from collections import deque
from collections.abc import Callable
from types import FrameType
from typing import Any, TypeVar

T = TypeVar("T")


class BlackboxFlightRecorder:
    """Records bounded call/line/exception frames and emits autopsy only on failure."""

    def __init__(self, max_events: int = 128) -> None:
        self.events: deque[dict[str, Any]] = deque(maxlen=max(8, max_events))
        self.autopsy: dict[str, Any] | None = None

    def _trace(self, frame: FrameType, event: str, arg: Any) -> Any:
        if event in {"call", "line", "exception"}:
            snap = {k: repr(v)[:80] for k, v in list(frame.f_locals.items())[:8]}
            self.events.append(
                {
                    "event": event,
                    "func": frame.f_code.co_name,
                    "line": frame.f_lineno,
                    "locals": snap,
                }
            )
        return self._trace

    def run(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Execute ``fn`` under flight recording; capture autopsy if an exception escapes."""
        self.events.clear()
        self.autopsy = None
        prev = sys.gettrace()
        sys.settrace(self._trace)
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            self.autopsy = {
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "captured_events": len(self.events),
                "tail_frames": list(self.events)[-16:],
            }
            raise
        finally:
            sys.settrace(prev)
