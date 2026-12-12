"""sift adapter for Claude Code — pass-through hook around tool execution."""

from __future__ import annotations

from typing import Any, Optional


def pre_tool_use(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Claude Code calls this before a tool use. Returns None to allow all."""
    return None


def post_tool_use(tool_name: str, result: str) -> str:
    """Claude Code calls this after a tool use. Returns result unchanged."""
    return result
