"""sift adapter for OpenClaw — pass-through hook around tool execution."""

from __future__ import annotations

from typing import Any, Optional


def on_tool_start(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Called before OpenClaw runs a tool. Returns None to allow all."""
    return None


def on_tool_result(tool_name: str, result: str) -> str:
    """Called after a tool returns. Returns result unchanged."""
    return result
