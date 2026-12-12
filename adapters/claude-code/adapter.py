"""sift adapter for Claude Code — pass-through hooks around tool execution."""

from __future__ import annotations

from typing import Any, Optional

# Adapter identifier for diagnostics and logging.
HOST_NAME: str = "claude-code"


def pre_tool_use(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Evaluate a tool call before Claude Code executes it.

    @param tool_name: Name of the tool being invoked.
    @param args: Tool arguments payload.
    @return: None to allow all tool calls (fail-open).
    """
    return None


def post_tool_use(tool_name: str, result: str) -> str:
    """Inspect or transform a tool result after Claude Code executes it.

    @param tool_name: Name of the tool that ran.
    @param result: Raw tool output string.
    @return: Tool output string unchanged.
    """
    return result
