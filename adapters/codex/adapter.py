"""sift adapter for Codex CLI — pass-through hooks around tool execution."""

from __future__ import annotations

from typing import Any, Optional

# Adapter identifier for diagnostics and logging.
HOST_NAME: str = "codex"


def before_tool_call(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Evaluate a tool call before Codex CLI executes it.

    @param tool_name: Name of the tool being invoked.
    @param args: Tool arguments payload.
    @return: None to allow all tool calls (fail-open).
    """
    return None


def after_tool_call(tool_name: str, result: str) -> str:
    """Inspect or transform a tool result after Codex CLI executes it.

    @param tool_name: Name of the tool that ran.
    @param result: Raw tool output string.
    @return: Tool output string unchanged.
    """
    return result
