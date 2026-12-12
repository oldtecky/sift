"""sift_core — shared core utilities for the sift cross-host plugin suite.

Provides safe-terminal detection, bounded TTL decision caching, API key lookup,
response-value helpers, and the GuardrailAdapter protocol.
No external API calls are made here — fail-open by design.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import time
from typing import Any, Optional, Protocol, runtime_checkable

# Package version shared across core, CLI, and installer.
VERSION: str = "0.0.1"

# Default cache entry time-to-live in seconds (5 minutes).
DEFAULT_CACHE_TTL_SECONDS: float = 300.0

# Upper bound on cached decisions to prevent unbounded memory growth.
MAX_CACHE_ENTRIES: int = 1024

# Shared logger for all sift modules and adapters.
logger: logging.Logger = logging.getLogger("sift")

# Read-only shell commands considered safe without external review.
_SAFE_TERMINAL_HEADS: frozenset[str] = frozenset({
    "ls", "pwd", "cd", "cat", "less", "head", "tail", "grep", "rg", "ag", "find",
    "file", "wc", "sort", "uniq", "awk", "sed", "echo", "printf", "which",
    "whereis", "type", "stat", "du", "df",
})

# Two-token read-only git subcommands considered safe without external review.
_SAFE_TERMINAL_PREFIXES: frozenset[str] = frozenset({
    "git status", "git diff", "git log", "git show", "git branch",
})

# In-memory TTL cache mapping sha256 keys to (monotonic_timestamp, decision).
_cache: dict[str, tuple[float, Optional[dict[str, str]]]] = {}

# Re-entrant lock protecting concurrent reads/writes to _cache.
_cache_lock: threading.RLock = threading.RLock()


@runtime_checkable
class GuardrailAdapter(Protocol):
    """Protocol defining the minimal cross-host guardrail adapter contract.

    Implementations wrap host-specific hook signatures and must fail open
    (returning None / unchanged result) on unexpected errors.
    """

    def pre_tool(self, tool_name: str, args: Any) -> Optional[dict[str, str]]:
        """Evaluate a tool call before execution.

        @param tool_name: Name of the tool being invoked.
        @param args: Tool arguments payload.
        @return: Optional block/decision dict, or None to allow execution.
        """
        ...

    def post_tool(self, tool_name: str, result: str) -> str:
        """Inspect or transform a tool result after execution.

        @param tool_name: Name of the tool that ran.
        @param result: Raw tool output string.
        @return: Original or transformed tool output string.
        """
        ...


def api_key() -> Optional[str]:
    """Return the configured API key from environment variables, if any.

    Checks ``OPENROUTER_API_KEY`` first, then ``SIFT_API_KEY``.

    @return: Non-empty API key string, or None when unconfigured.
    """
    return os.environ.get("OPENROUTER_API_KEY") or os.environ.get("SIFT_API_KEY") or None


def is_safe_terminal(cmd: str) -> bool:
    """Determine whether a shell command is a known read-only operation.

    @param cmd: Raw shell command string.
    @return: True if the command head or two-token prefix is in the allowlist.
    """
    if not isinstance(cmd, str):
        return False
    parts = cmd.strip().split()
    if not parts:
        return False
    head = parts[0]
    first_two = " ".join(parts[:2])
    return head in _SAFE_TERMINAL_HEADS or first_two in _SAFE_TERMINAL_PREFIXES


def cache_key(tool_name: str, args: Any) -> str:
    """Compute a deterministic SHA-256 cache key for a tool invocation.

    Dictionary arguments are serialized with sorted keys so key ordering does
    not cause spurious cache misses.

    @param tool_name: Name of the invoked tool.
    @param args: Tool arguments (dict, str, or arbitrary value).
    @return: Hex-encoded SHA-256 digest string.
    """
    if isinstance(args, dict):
        try:
            serialized = json.dumps(args, sort_keys=True, separators=(",", ":"), default=str)
        except (TypeError, ValueError):
            serialized = repr(args)
    else:
        serialized = str(args)
    raw = f"{tool_name}:{serialized}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_cached(key: str, ttl_seconds: float = DEFAULT_CACHE_TTL_SECONDS) -> Optional[dict[str, str]]:
    """Retrieve a cached guardrail decision if it has not expired.

    @param key: Cache key produced by ``cache_key``.
    @param ttl_seconds: Maximum age in seconds before the entry is evicted.
    @return: Cached decision dict, or None if missing or expired.
    """
    with _cache_lock:
        entry = _cache.get(key)
        if not entry:
            return None
        ts, val = entry
        if time.monotonic() - ts > ttl_seconds:
            _cache.pop(key, None)
            return None
        return val


def set_cached(key: str, val: Optional[dict[str, str]]) -> None:
    """Store a guardrail decision in the bounded in-memory cache.

    Evicts the oldest entry when ``MAX_CACHE_ENTRIES`` is reached.

    @param key: Cache key produced by ``cache_key``.
    @param val: Decision dict or None.
    """
    with _cache_lock:
        if key not in _cache and len(_cache) >= MAX_CACHE_ENTRIES:
            oldest_key = next(iter(_cache))
            _cache.pop(oldest_key, None)
        _cache[key] = (time.monotonic(), val)


def clear_cache() -> None:
    """Remove all entries from the in-memory decision cache."""
    with _cache_lock:
        _cache.clear()


def answers(data: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Safely extract the ``answers`` mapping from a decision response payload.

    @param data: Parsed JSON response dictionary or None.
    @return: Dictionary of answers, or an empty dict if absent.
    """
    if not isinstance(data, dict):
        return {}
    extracted = data.get("answers")
    return extracted if isinstance(extracted, dict) else {}


def num(value: Any) -> Optional[float]:
    """Convert an int or float (excluding bool) to a float.

    @param value: Arbitrary value to coerce.
    @return: Float value, or None if value is a bool or non-numeric.
    """
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
