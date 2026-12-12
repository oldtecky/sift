"""sift plugin — Cross-host plugin for Hermes Agent.

Registers ``pre_tool_call`` and ``transform_tool_result`` hooks.
Both are pass-through (fail-open) — no external API calls, no blocking.
"""

from __future__ import annotations

from typing import Any, Optional

# Hook names registered with the Hermes plugin context.
REGISTERED_HOOKS: tuple[str, str] = ("pre_tool_call", "transform_tool_result")


def _on_pre_tool_call(
    tool_name: str = "",
    args: Any = None,
    **_: Any,
) -> Optional[dict[str, str]]:
    """Pre-tool-call hook invoked by Hermes before tool execution.

    @param tool_name: Name of the tool about to run.
    @param args: Arguments passed to the tool.
    @return: None to allow all tool calls (fail-open).
    """
    return None


def _on_transform_tool_result(
    tool_name: str = "",
    args: Any = None,
    result: Any = None,
    **_: Any,
) -> Optional[str]:
    """Transform-tool-result hook invoked by Hermes after tool execution.

    @param tool_name: Name of the tool that executed.
    @param args: Arguments passed to the tool.
    @param result: Raw output returned by the tool.
    @return: None to leave the tool output unchanged.
    """
    return None


def register(ctx: Any) -> None:
    """Register sift lifecycle hooks on the Hermes plugin context.

    @param ctx: Hermes plugin context exposing ``register_hook(name, fn)``.
    """
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("transform_tool_result", _on_transform_tool_result)
