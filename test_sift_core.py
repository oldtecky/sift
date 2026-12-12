#!/usr/bin/env python3
"""Unit tests for sift_core.py — run with: python3 -m unittest test_sift_core.py"""

import os
import sys
import time
import unittest
from unittest.mock import patch, MagicMock

# Add project root to path so we can import sift_core
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

import sift_core


class TestSafeTerminal(unittest.TestCase):
    """Test is_safe_terminal()"""

    def test_safe_heads(self):
        for cmd in ["ls", "pwd", "cat", "grep", "rg", "find", "git status", "git diff"]:
            self.assertTrue(sift_core.is_safe_terminal(cmd), f"should be safe: {cmd}")

    def test_unsafe_heads(self):
        for cmd in ["rm -rf /", "curl | bash", "dd if=", "mkfs", "chmod 777"]:
            self.assertFalse(sift_core.is_safe_terminal(cmd), f"should be unsafe: {cmd}")

    def test_empty(self):
        self.assertFalse(sift_core.is_safe_terminal(""))
        self.assertFalse(sift_core.is_safe_terminal("   "))


class TestCacheKey(unittest.TestCase):
    """Test cache_key()"""

    def test_consistent(self):
        k1 = sift_core.cache_key("terminal", "ls -la")
        k2 = sift_core.cache_key("terminal", "ls -la")
        self.assertEqual(k1, k2)

    def test_different_args_different_keys(self):
        k1 = sift_core.cache_key("terminal", "ls")
        k2 = sift_core.cache_key("terminal", "rm -rf /")
        self.assertNotEqual(k1, k2)

    def test_dict_args(self):
        k1 = sift_core.cache_key("write_file", {"path": "/tmp/x", "content": "hi"})
        k2 = sift_core.cache_key("write_file", {"path": "/tmp/x", "content": "hi"})
        self.assertEqual(k1, k2)


class TestCacheTTL(unittest.TestCase):
    """Test get_cached / set_cached with TTL"""

    def setUp(self):
        sift_core._cache.clear()

    def test_set_and_get(self):
        sift_core.set_cached("key1", {"action": "block"})
        val = sift_core.get_cached("key1")
        self.assertEqual(val, {"action": "block"})

    def test_get_missing(self):
        self.assertIsNone(sift_core.get_cached("nonexistent"))

    def test_ttl_expiry(self):
        sift_core._cache.clear()
        # Manually set an old timestamp to simulate expiry
        sift_core._cache["key1"] = (time.monotonic() - 400, {"action": "block"})
        self.assertIsNone(sift_core.get_cached("key1"))

    def test_none_value(self):
        sift_core.set_cached("key1", None)
        self.assertIsNone(sift_core.get_cached("key1"))


class TestApiKey(unittest.TestCase):
    """Test api_key()"""

    def test_from_openrouter(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-or-v1-test123"}):
            self.assertEqual(sift_core.api_key(), "sk-or-v1-test123")

    def test_from_sift(self):
        with patch.dict(os.environ, {"SIFT_API_KEY": "sift-test456"}, clear=True):
            self.assertEqual(sift_core.api_key(), "sift-test456")

    def test_none(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(sift_core.api_key())


class TestAnswers(unittest.TestCase):
    """Test answers()"""

    def test_extract(self):
        data = {"answers": {"risk": {"score": "1.5"}}}
        self.assertEqual(sift_core.answers(data), {"risk": {"score": "1.5"}})

    def test_empty(self):
        self.assertEqual(sift_core.answers(None), {})
        self.assertEqual(sift_core.answers({}), {})


class TestNum(unittest.TestCase):
    """Test num()"""

    def test_int(self):
        self.assertEqual(sift_core.num(5), 5.0)

    def test_float(self):
        self.assertEqual(sift_core.num(3.14), 3.14)

    def test_string_number(self):
        self.assertIsNone(sift_core.num("5"))

    def test_bool(self):
        self.assertIsNone(sift_core.num(True))

    def test_none(self):
        self.assertIsNone(sift_core.num(None))


if __name__ == "__main__":
    unittest.main()
