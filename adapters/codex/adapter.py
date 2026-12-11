"""sift adapter for Codex CLI — guardrail hook around tool execution.
"""

from __future__ import annotations

from typing import Any, Optional

from sift_core import pre_tool_guard, transform_result


def before_tool_call(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Codex calls this before executing a tool."""
    return pre_tool_guard(tool_name, args)


def after_tool_call(tool_name: str, result: str) -> str:
    """Codex calls this after a tool returns."""
    return transform_result(tool_name, result)
