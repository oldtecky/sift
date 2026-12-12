"""sift_core — shared core utilities for the sift cross-host plugin suite.

Provides safe-terminal detection, cache helpers, and answer/number extraction.
No external API calls — fail-safe by design.
"""

from __future__ import annotations

import hashlib
import logging
import os
import time
from typing import Any, Optional

logger = logging.getLogger("sift")

_SAFE_TERMINAL_HEADS = {
    "ls", "pwd", "cd", "cat", "less", "head", "tail", "grep", "rg", "ag", "find",
    "file", "wc", "sort", "uniq", "awk", "sed", "echo", "printf", "which",
    "whereis", "type", "stat", "du", "df",
}
_SAFE_TERMINAL_PREFIXES = {
    "git status", "git diff", "git log", "git show", "git branch",
}

_cache: dict[str, tuple[float, Optional[dict[str, str]]]] = {}


def api_key() -> Optional[str]:
    return os.environ.get("OPENROUTER_API_KEY") or os.environ.get("SIFT_API_KEY")


def is_safe_terminal(cmd: str) -> bool:
    parts = cmd.strip().split()
    if not parts:
        return False
    head = parts[0]
    first_two = " ".join(parts[:2])
    return head in _SAFE_TERMINAL_HEADS or first_two in _SAFE_TERMINAL_PREFIXES


def cache_key(tool_name: str, args: Any) -> str:
    raw = f"{tool_name}:{args!s}" if isinstance(args, dict) else f"{tool_name}:{args}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def get_cached(key: str) -> Optional[Optional[dict[str, str]]]:
    entry = _cache.get(key)
    if not entry:
        return None
    ts, val = entry
    if time.monotonic() - ts > 300:
        _cache.pop(key, None)
        return None
    return val


def set_cached(key: str, val: Optional[dict[str, str]]) -> None:
    _cache[key] = (time.monotonic(), val)


def answers(data: Optional[dict[str, Any]]) -> dict[str, Any]:
    return (data or {}).get("answers", {}) or {}


def num(value: Any) -> Optional[float]:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
