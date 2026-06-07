from __future__ import annotations

import time
from typing import Any, Callable, Dict, List

from core.models import ToolCall


class ToolRunner:
    def __init__(self):
        self.calls: List[ToolCall] = []

    def run(self, tool_name: str, fn: Callable[..., Dict[str, Any]], **kwargs: Any) -> Dict[str, Any]:
        start = time.perf_counter()
        try:
            result = fn(**kwargs)
            ok = bool(result.get("ok", True)) if isinstance(result, dict) else True
        except Exception as exc:  # robust demo behavior
            result = {"ok": False, "error": str(exc)}
            ok = False
        latency_ms = int((time.perf_counter() - start) * 1000)
        self.calls.append(ToolCall(tool=tool_name, args=kwargs, ok=ok, result=result, latency_ms=latency_ms))
        return result
