"""sift adapter for OpenClaw — guardrail hook around tool execution.
"""

from __future__ import annotations

from typing import Any, Optional

from sift_core import pre_tool_guard, transform_result


def on_tool_start(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Called before OpenClaw runs a tool. Return block dict to refuse, or None to allow."""
    return pre_tool_guard(tool_name, args)


def on_tool_result(tool_name: str, result: str) -> str:
    """Called after a tool returns. Returns possibly banner-prefixed result."""
    return transform_result(tool_name, result)
