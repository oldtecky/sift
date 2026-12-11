"""sift adapter for Claude Code — guardrail hook around tool execution.
"""

from __future__ import annotations

from typing import Any, Optional

from sift_core import pre_tool_guard, transform_result


def pre_tool_use(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Claude Code calls this before a tool use."""
    return pre_tool_guard(tool_name, args)


def post_tool_use(tool_name: str, result: str) -> str:
    """Claude Code calls this after a tool use."""
    return transform_result(tool_name, result)
