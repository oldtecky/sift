#!/usr/bin/env python3
"""Unit tests for all host adapters (Hermes, OpenClaw, Codex, Claude Code)."""

from __future__ import annotations

import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _load_module(module_name: str, rel_path: str):
    """Load an adapter module by relative path without requiring package hyphens."""
    spec = importlib.util.spec_from_file_location(module_name, PROJECT_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAdapters(unittest.TestCase):
    """Verify pass-through fail-open behavior for all host adapters."""

    def test_hermes_adapter_registers_and_passes_through(self) -> None:
        hermes = _load_module("sift_hermes_adapter", "adapters/hermes/__init__.py")
        ctx = MagicMock()
        hermes.register(ctx)

        self.assertEqual(ctx.register_hook.call_count, 2)
        registered = {call.args[0]: call.args[1] for call in ctx.register_hook.call_args_list}
        self.assertIn("pre_tool_call", registered)
        self.assertIn("transform_tool_result", registered)
        self.assertIsNone(registered["pre_tool_call"]("bash", {"cmd": "ls"}))
        self.assertIsNone(registered["transform_tool_result"]("bash", {"cmd": "ls"}, "ok"))

    def test_openclaw_adapter_passes_through(self) -> None:
        openclaw = _load_module("sift_openclaw_adapter", "adapters/openclaw/adapter.py")
        self.assertIsNone(openclaw.on_tool_start("terminal", "ls"))
        self.assertEqual(openclaw.on_tool_result("terminal", "output"), "output")

    def test_codex_adapter_passes_through(self) -> None:
        codex = _load_module("sift_codex_adapter", "adapters/codex/adapter.py")
        self.assertIsNone(codex.before_tool_call("terminal", "ls"))
        self.assertEqual(codex.after_tool_call("terminal", "output"), "output")

    def test_claude_code_adapter_passes_through(self) -> None:
        claude = _load_module("sift_claude_adapter", "adapters/claude-code/adapter.py")
        self.assertIsNone(claude.pre_tool_use("terminal", "ls"))
        self.assertEqual(claude.post_tool_use("terminal", "output"), "output")


if __name__ == "__main__":
    unittest.main()
