"""sift adapter for OpenClaw — pass-through hooks around tool execution."""

from __future__ import annotations

from typing import Any, Optional

# Adapter identifier for diagnostics and logging.
HOST_NAME: str = "openclaw"


def on_tool_start(tool_name: str, args: Any) -> Optional[dict[str, str]]:
    """Evaluate a tool call before OpenClaw executes it.

    @param tool_name: Name of the tool being invoked.
    @param args: Tool arguments payload.
    @return: None to allow all tool calls (fail-open).
    """
    return None


def on_tool_result(tool_name: str, result: str) -> str:
    """Inspect or transform a tool result after OpenClaw executes it.

    @param tool_name: Name of the tool that ran.
    @param result: Raw tool output string.
    @return: Tool output string unchanged.
    """
    return result
