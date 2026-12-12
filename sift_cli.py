"""sift_cli — command-line interface for inspecting and verifying sift.

Provides ``status``, ``doctor``, ``check``, and ``version`` subcommands
for local diagnostics without making external network calls.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

import sift_core

# Default directory where sift adapters and logs are installed.
DEFAULT_INSTALL_DIR_NAME: str = ".sift"

# Expected host adapter directories relative to ~/.sift/adapters/.
HOST_ADAPTER_PATHS: dict[str, str] = {
    "openclaw": "adapters/openclaw/adapter.py",
    "codex": "adapters/codex/adapter.py",
    "claude": "adapters/claude-code/adapter.py",
    "vscode": "adapters/vscode/extension.js",
}


def _home_dir() -> Path:
    """Resolve the current user's home directory, respecting ``HOME`` overrides.

    @return: Path object pointing to the active home directory.
    """
    return Path(os.environ.get("HOME") or Path.home())


def collect_status(home: Optional[Path] = None) -> dict[str, Any]:
    """Collect installation status for sift core, hosts, and adapters.

    @param home: Optional home directory override (defaults to user home).
    @return: Dictionary summarizing version, install paths, and detected hosts.
    """
    base_home = home or _home_dir()
    install_dir = base_home / DEFAULT_INSTALL_DIR_NAME
    hermes_dir = base_home / ".hermes" / "plugins" / "sift"
    antigravity_ext = (
        base_home / ".antigravity-ide" / "extensions" / f"oldtecky.sift-{sift_core.VERSION}-universal"
    )

    hosts_detected = {
        "hermes": bool(shutil.which("hermes") or (base_home / ".hermes" / "config.yaml").is_file()),
        "vscode": bool(
            shutil.which("code")
            or shutil.which("cursor")
            or shutil.which("antigravity")
            or (base_home / ".antigravity-ide").is_dir()
        ),
        "openclaw": bool(shutil.which("openclaw")),
        "codex": bool(shutil.which("codex")),
        "claude": bool(shutil.which("claude") or shutil.which("claude-code")),
    }

    adapters_installed: dict[str, bool] = {
        name: (install_dir / rel_path).is_file()
        for name, rel_path in HOST_ADAPTER_PATHS.items()
    }
    adapters_installed["hermes"] = (hermes_dir / "__init__.py").is_file()
    adapters_installed["antigravity_extension"] = (antigravity_ext / "package.json").is_file()

    return {
        "version": sift_core.VERSION,
        "install_dir": str(install_dir),
        "core_installed": (install_dir / "sift_core.py").is_file(),
        "hosts_detected": hosts_detected,
        "adapters_installed": adapters_installed,
    }


def run_doctor(home: Optional[Path] = None) -> dict[str, Any]:
    """Run local environment and dependency diagnostics.

    @param home: Optional home directory override.
    @return: Dictionary containing individual check results and overall ``ok`` boolean.
    """
    status = collect_status(home=home)
    checks: dict[str, dict[str, Any]] = {
        "python3": {
            "ok": sys.version_info >= (3, 8),
            "detail": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        },
        "curl_or_wget": {
            "ok": bool(shutil.which("curl") or shutil.which("wget")),
            "detail": "curl" if shutil.which("curl") else ("wget" if shutil.which("wget") else "missing"),
        },
        "unzip": {
            "ok": bool(shutil.which("unzip")),
            "detail": shutil.which("unzip") or "missing (needed for VSCode extension)",
            "optional": True,
        },
        "httpx": {
            "ok": importlib.util.find_spec("httpx") is not None,
            "detail": "installed" if importlib.util.find_spec("httpx") is not None else "not installed (fail-open)",
            "optional": True,
        },
    }

    required_ok = all(
        item["ok"] for item in checks.values() if not item.get("optional", False)
    )
    return {
        "ok": required_ok,
        "checks": checks,
        "status": status,
    }


def evaluate_tool_check(tool_name: str, args_text: str) -> dict[str, Any]:
    """Evaluate a tool call locally using ``sift_core`` fail-open heuristics.

    @param tool_name: Name of the tool (e.g. ``terminal``, ``bash``).
    @param args_text: Command or argument string to evaluate.
    @return: Structured evaluation result with cache key and safety classification.
    """
    normalized = tool_name.strip().lower()
    terminal_tools = {"terminal", "bash", "shell", "run_command", "exec"}
    is_terminal = normalized in terminal_tools
    safe = sift_core.is_safe_terminal(args_text) if is_terminal else None

    return {
        "tool": tool_name,
        "args": args_text,
        "is_terminal": is_terminal,
        "safe_terminal": safe,
        "decision": "allow" if (safe is True or not is_terminal) else "review",
        "cache_key": sift_core.cache_key(tool_name, args_text),
    }


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for ``sift``.

    @return: Configured ``argparse.ArgumentParser`` instance.
    """
    parser = argparse.ArgumentParser(
        prog="sift",
        description="Sift — Cross-Host AI Guardrail CLI",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("version", help="Print the sift version.")

    status_parser = subparsers.add_parser("status", help="Show detected hosts and installed adapters.")
    status_parser.add_argument("--json", action="store_true", help="Output status as JSON.")

    doctor_parser = subparsers.add_parser("doctor", help="Verify local dependencies and installation health.")
    doctor_parser.add_argument("--json", action="store_true", help="Output diagnostics as JSON.")

    check_parser = subparsers.add_parser("check", help="Evaluate a tool call locally (fail-open dry run).")
    check_parser.add_argument("--json", action="store_true", help="Output evaluation as JSON.")
    check_parser.add_argument("tool_name", help="Tool name (e.g., terminal, bash, read_file).")
    check_parser.add_argument("args", nargs=argparse.REMAINDER, help="Command or argument string.")

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for the ``sift`` CLI command.

    @param argv: Optional argument vector (defaults to ``sys.argv[1:]``).
    @return: Process exit code (0 on success, 1 on failed doctor check or usage error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "version":
        print(f"sift {sift_core.VERSION}")
        return 0

    if args.command == "status":
        status = collect_status()
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            print(f"sift {status['version']} ({status['install_dir']})")
            print(f"Core installed: {'yes' if status['core_installed'] else 'no'}")
            print("Detected hosts:")
            for host, found in status["hosts_detected"].items():
                print(f"  - {host}: {'yes' if found else 'no'}")
            print("Installed adapters:")
            for adapter, installed in status["adapters_installed"].items():
                print(f"  - {adapter}: {'yes' if installed else 'no'}")
        return 0

    if args.command == "doctor":
        report = run_doctor()
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for name, info in report["checks"].items():
                mark = "PASS" if info["ok"] else ("WARN" if info.get("optional") else "FAIL")
                print(f"[{mark}] {name}: {info['detail']}")
        return 0 if report["ok"] else 1

    if args.command == "check":
        raw_args = list(args.args)
        emit_json = bool(args.json)
        if "--json" in raw_args:
            emit_json = True
            raw_args = [item for item in raw_args if item != "--json"]
        if raw_args and raw_args[0] == "--":
            raw_args = raw_args[1:]
        args_text = " ".join(raw_args)
        result = evaluate_tool_check(args.tool_name, args_text)
        if emit_json:
            print(json.dumps(result, indent=2))
        else:
            print(f"tool={result['tool']} decision={result['decision']} safe_terminal={result['safe_terminal']}")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
