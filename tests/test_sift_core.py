#!/usr/bin/env python3
"""Unit tests for sift_core.py — run with: python3 -m unittest tests/test_sift_core.py"""

from __future__ import annotations

import os
import sys
import time
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import sift_core


class TestSafeTerminal(unittest.TestCase):
    """Test is_safe_terminal()"""

    def test_safe_heads(self) -> None:
        for cmd in ["ls", "pwd", "cat", "grep", "rg", "find", "git status", "git diff", "git log"]:
            self.assertTrue(sift_core.is_safe_terminal(cmd), f"should be safe: {cmd}")

    def test_unsafe_heads(self) -> None:
        for cmd in ["rm -rf /", "curl | bash", "dd if=", "mkfs", "chmod 777", "git push --force"]:
            self.assertFalse(sift_core.is_safe_terminal(cmd), f"should be unsafe: {cmd}")

    def test_empty_and_non_string(self) -> None:
        self.assertFalse(sift_core.is_safe_terminal(""))
        self.assertFalse(sift_core.is_safe_terminal("   "))
        self.assertFalse(sift_core.is_safe_terminal(None))  # type: ignore[arg-type]


class TestCacheKey(unittest.TestCase):
    """Test cache_key()"""

    def test_consistent(self) -> None:
        k1 = sift_core.cache_key("terminal", "ls -la")
        k2 = sift_core.cache_key("terminal", "ls -la")
        self.assertEqual(k1, k2)

    def test_different_args_different_keys(self) -> None:
        k1 = sift_core.cache_key("terminal", "ls")
        k2 = sift_core.cache_key("terminal", "rm -rf /")
        self.assertNotEqual(k1, k2)

    def test_dict_args_order_independent(self) -> None:
        k1 = sift_core.cache_key("write_file", {"path": "/tmp/x", "content": "hi"})
        k2 = sift_core.cache_key("write_file", {"content": "hi", "path": "/tmp/x"})
        self.assertEqual(k1, k2)

    def test_unserializable_dict_fallback(self) -> None:
        class Unserializable:
            def __str__(self) -> str:
                raise TypeError("cannot stringify")

        key = sift_core.cache_key("tool", {"obj": Unserializable()})
        self.assertEqual(len(key), 64)


class TestCacheTTL(unittest.TestCase):
    """Test get_cached / set_cached / clear_cache with TTL and bounds"""

    def setUp(self) -> None:
        sift_core.clear_cache()

    def test_set_and_get(self) -> None:
        sift_core.set_cached("key1", {"action": "block"})
        self.assertEqual(sift_core.get_cached("key1"), {"action": "block"})

    def test_get_missing(self) -> None:
        self.assertIsNone(sift_core.get_cached("nonexistent"))

    def test_ttl_expiry(self) -> None:
        sift_core._cache["key1"] = (time.monotonic() - 400, {"action": "block"})
        self.assertIsNone(sift_core.get_cached("key1"))
        self.assertNotIn("key1", sift_core._cache)

    def test_none_value(self) -> None:
        sift_core.set_cached("key1", None)
        self.assertIsNone(sift_core.get_cached("key1"))

    def test_bounded_eviction(self) -> None:
        for i in range(sift_core.MAX_CACHE_ENTRIES + 5):
            sift_core.set_cached(f"k-{i}", {"action": "allow"})
        self.assertEqual(len(sift_core._cache), sift_core.MAX_CACHE_ENTRIES)
        self.assertIsNone(sift_core.get_cached("k-0"))
        self.assertEqual(sift_core.get_cached(f"k-{sift_core.MAX_CACHE_ENTRIES + 4}"), {"action": "allow"})


class TestApiKey(unittest.TestCase):
    """Test api_key()"""

    def test_from_openrouter(self) -> None:
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-v1-test123"}, clear=True):
            self.assertEqual(sift_core.api_key(), "sk-or-v1-test123")

    def test_from_sift(self) -> None:
        with patch.dict(os.environ, {"SIFT_API_KEY": "sift-test456"}, clear=True):
            self.assertEqual(sift_core.api_key(), "sift-test456")

    def test_empty_returns_none(self) -> None:
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}, clear=True):
            self.assertIsNone(sift_core.api_key())


class TestAnswers(unittest.TestCase):
    """Test answers()"""

    def test_extract(self) -> None:
        data = {"answers": {"risk": {"score": "1.5"}}}
        self.assertEqual(sift_core.answers(data), {"risk": {"score": "1.5"}})

    def test_empty_and_invalid(self) -> None:
        self.assertEqual(sift_core.answers(None), {})
        self.assertEqual(sift_core.answers({}), {})
        self.assertEqual(sift_core.answers({"answers": "invalid"}), {})


class TestNum(unittest.TestCase):
    """Test num()"""

    def test_int(self) -> None:
        self.assertEqual(sift_core.num(5), 5.0)

    def test_float(self) -> None:
        self.assertEqual(sift_core.num(3.14), 3.14)

    def test_string_number(self) -> None:
        self.assertIsNone(sift_core.num("5"))

    def test_bool(self) -> None:
        self.assertIsNone(sift_core.num(True))

    def test_none(self) -> None:
        self.assertIsNone(sift_core.num(None))


class TestGuardrailAdapterProtocol(unittest.TestCase):
    """Test GuardrailAdapter runtime_checkable protocol."""

    def test_protocol_compliance(self) -> None:
        class DummyAdapter:
            def pre_tool(self, tool_name: str, args: object) -> None:
                return None

            def post_tool(self, tool_name: str, result: str) -> str:
                return result

        self.assertIsInstance(DummyAdapter(), sift_core.GuardrailAdapter)


if __name__ == "__main__":
    unittest.main()
