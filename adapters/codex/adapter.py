"""sift adapter for Codex CLI — pass-through hook around tool execution."""

from __future__ import annotations

from typing import Any, Optional


def before_tool_call(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Codex calls this before executing a tool. Returns None to allow all."""
    return None


def after_tool_call(tool_name: str, result: str) -> str:
    """Codex calls this after a tool returns. Returns result unchanged."""
    return result
