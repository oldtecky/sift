#!/usr/bin/env python3
"""Unit tests for sift_cli.py."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import sift_cli
import sift_core


class TestSiftCli(unittest.TestCase):
    """Unit tests for sift_cli commands and helpers."""

    def test_version_command(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = sift_cli.main(["version"])
        self.assertEqual(rc, 0)
        self.assertIn(sift_core.VERSION, buf.getvalue())

    def test_status_json_with_isolated_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".sift").mkdir()
            (home / ".sift" / "sift_core.py").write_text("# core", encoding="utf-8")
            (home / ".hermes" / "plugins" / "sift").mkdir(parents=True)
            (home / ".hermes" / "plugins" / "sift" / "__init__.py").write_text("# hermes", encoding="utf-8")

            with patch.dict(os.environ, {"HOME": str(home)}), patch("shutil.which", return_value=None):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sift_cli.main(["status", "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertTrue(payload["core_installed"])
            self.assertTrue(payload["adapters_installed"]["hermes"])
            self.assertFalse(payload["adapters_installed"]["codex"])

    def test_doctor_passes_when_required_tools_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"HOME": tmp}), patch("shutil.which", return_value="/usr/bin/curl"):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sift_cli.main(["doctor", "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertTrue(payload["ok"])

    def test_doctor_fails_when_curl_and_wget_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"HOME": tmp}), patch("shutil.which", return_value=None):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sift_cli.main(["doctor"])
            self.assertEqual(rc, 1)
            self.assertIn("[FAIL] curl_or_wget", buf.getvalue())

    def test_check_safe_and_unsafe_terminal(self) -> None:
        buf_safe = io.StringIO()
        with redirect_stdout(buf_safe):
            rc_safe = sift_cli.main(["check", "bash", "ls", "-la", "--json"])
        self.assertEqual(rc_safe, 0)
        safe_data = json.loads(buf_safe.getvalue())
        self.assertEqual(safe_data["decision"], "allow")
        self.assertTrue(safe_data["safe_terminal"])

        buf_unsafe = io.StringIO()
        with redirect_stdout(buf_unsafe):
            rc_unsafe = sift_cli.main(["check", "bash", "rm", "-rf", "/", "--json"])
        self.assertEqual(rc_unsafe, 0)
        unsafe_data = json.loads(buf_unsafe.getvalue())
        self.assertEqual(unsafe_data["decision"], "review")
        self.assertFalse(unsafe_data["safe_terminal"])

    def test_check_non_terminal_tool(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = sift_cli.main(["check", "read_file", "README.md"])
        self.assertEqual(rc, 0)
        self.assertIn("decision=allow", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
