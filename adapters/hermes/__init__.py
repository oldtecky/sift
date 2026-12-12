"""sift plugin — Cross-host plugin for Hermes Agent.

Registers pre_tool_call and transform_tool_result hooks.
Both are pass-through (allow all) — no external API calls, no blocking.
"""

from __future__ import annotations

from typing import Any, Optional


def _on_pre_tool_call(tool_name: str = "", args: Any = None, **_: Any) -> Optional[dict[str, str]]:
    """Pre-tool-call hook. Returns None to allow all tool calls."""
    return None


def _on_transform_tool_result(tool_name: str = "", args: Any = None, result: Any = None, **_: Any) -> Optional[str]:
    """Transform tool result hook. Returns None to leave output unchanged."""
    return None


def register(ctx) -> None:
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("transform_tool_result", _on_transform_tool_result)
