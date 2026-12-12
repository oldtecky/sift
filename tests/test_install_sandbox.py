#!/usr/bin/env python3
"""Sandbox integration tests for install.sh and clean.sh."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Optional

SIFT_PROJECT = Path(__file__).resolve().parent.parent
INSTALL_SH = SIFT_PROJECT / "install.sh"
CLEAN_SH = SIFT_PROJECT / "clean.sh"

# Minimal system PATH containing standard POSIX utilities (bash, curl, python3, etc.)
# without host-specific IDE/npm binaries that could trigger slow network installs.
ISOLATED_BASE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"


def _create_fake_cmd(bindir: Path, name: str, body: str = "#!/usr/bin/env bash\nexit 0\n") -> None:
    """Create an executable stub command inside a sandbox bin directory."""
    cmd_path = bindir / name
    cmd_path.write_text(body, encoding="utf-8")
    cmd_path.chmod(0o755)


def _run_script(
    script: Path,
    sandbox_home: Path,
    extra_env: Optional[dict[str, str]] = None,
    args: Optional[list[str]] = None,
    timeout: int = 20,
) -> subprocess.CompletedProcess[str]:
    """Execute install.sh or clean.sh in an isolated HOME and PATH."""
    env = os.environ.copy()
    env["HOME"] = str(sandbox_home)
    env["REPO_RAW"] = "https://raw.githubusercontent.com/nonexistent/repo/master"
    env["PATH"] = f"{os.path.dirname(os.sys.executable)}:{ISOLATED_BASE_PATH}"
    if extra_env:
        env.update(extra_env)

    return subprocess.run(
        ["bash", str(script), *(args or [])],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
        cwd=str(SIFT_PROJECT),
    )


class TestInstallAndCleanSandbox(unittest.TestCase):
    """End-to-end sandbox tests for install.sh and clean.sh."""

    def setUp(self) -> None:
        self.sandbox_home = Path(tempfile.mkdtemp(prefix="sift-sandbox-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.sandbox_home, ignore_errors=True)

    def test_cli_version_and_help(self) -> None:
        res_ver = _run_script(INSTALL_SH, self.sandbox_home, args=["--version"])
        self.assertEqual(res_ver.returncode, 0)
        self.assertIn("sift ", res_ver.stdout)

        res_help = _run_script(INSTALL_SH, self.sandbox_home, args=["--help"])
        self.assertEqual(res_help.returncode, 0)
        self.assertIn("--skip", res_help.stdout)
        self.assertIn("--only", res_help.stdout)

    def test_hermes_files_installed_via_config_detection(self) -> None:
        hermes_cfg = self.sandbox_home / ".hermes" / "config.yaml"
        hermes_cfg.parent.mkdir(parents=True)
        hermes_cfg.write_text("model: default\n", encoding="utf-8")

        res = _run_script(INSTALL_SH, self.sandbox_home, args=["--yes"])
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("SIFT ", res.stdout)

        target = self.sandbox_home / ".hermes" / "plugins" / "sift"
        self.assertTrue((target / "__init__.py").is_file())
        self.assertTrue((target / "plugin.yaml").is_file())
        self.assertTrue((target / "sift_core.py").is_file())
        self.assertTrue((self.sandbox_home / ".sift" / "sift_core.py").is_file())

    def test_openclaw_not_detected_without_path(self) -> None:
        res = _run_script(INSTALL_SH, self.sandbox_home, args=["--yes"])
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertFalse((self.sandbox_home / ".sift" / "adapters" / "openclaw").exists())

    def test_openclaw_detected_when_in_path(self) -> None:
        bindir = self.sandbox_home / "bin"
        bindir.mkdir()
        _create_fake_cmd(bindir, "openclaw")

        res = _run_script(
            INSTALL_SH,
            self.sandbox_home,
            extra_env={"PATH": f"{bindir}:{os.path.dirname(os.sys.executable)}:{ISOLATED_BASE_PATH}"},
            args=["--yes"],
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

        oc_target = self.sandbox_home / ".sift" / "adapters" / "openclaw"
        self.assertTrue((oc_target / "adapter.py").is_file())
        self.assertTrue((oc_target / "sift_core.py").is_file())

    def test_skip_flag_and_env_exclude_hosts(self) -> None:
        bindir = self.sandbox_home / "bin"
        bindir.mkdir()
        _create_fake_cmd(bindir, "openclaw")
        _create_fake_cmd(bindir, "codex")

        res = _run_script(
            INSTALL_SH,
            self.sandbox_home,
            extra_env={"PATH": f"{bindir}:{os.path.dirname(os.sys.executable)}:{ISOLATED_BASE_PATH}"},
            args=["--skip", "openclaw", "--yes"],
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertFalse((self.sandbox_home / ".sift" / "adapters" / "openclaw").exists())
        self.assertTrue((self.sandbox_home / ".sift" / "adapters" / "codex" / "adapter.py").is_file())

    def test_only_flag_filters_hosts(self) -> None:
        bindir = self.sandbox_home / "bin"
        bindir.mkdir()
        _create_fake_cmd(bindir, "openclaw")
        _create_fake_cmd(bindir, "claude")

        res = _run_script(
            INSTALL_SH,
            self.sandbox_home,
            extra_env={"PATH": f"{bindir}:{os.path.dirname(os.sys.executable)}:{ISOLATED_BASE_PATH}"},
            args=["--only", "claude", "--yes"],
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertFalse((self.sandbox_home / ".sift" / "adapters" / "openclaw").exists())
        self.assertTrue((self.sandbox_home / ".sift" / "adapters" / "claude-code" / "adapter.py").is_file())

    def test_clean_sh_removes_artifacts_and_extensions_json_entry(self) -> None:
        sift_dir = self.sandbox_home / ".sift"
        hermes_dir = self.sandbox_home / ".hermes" / "plugins" / "sift"
        ext_root = self.sandbox_home / ".antigravity-ide" / "extensions"
        ext_dir = ext_root / "oldtecky.sift-0.0.1-universal"
        for d in (sift_dir, hermes_dir, ext_dir):
            d.mkdir(parents=True)
            (d / "dummy.txt").write_text("x", encoding="utf-8")

        ext_json = ext_root / "extensions.json"
        ext_json.write_text(
            json.dumps([
                {"identifier": {"id": "oldtecky.sift"}},
                {"identifier": {"id": "other.ext"}},
            ]),
            encoding="utf-8",
        )

        res = _run_script(CLEAN_SH, self.sandbox_home)
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertFalse(sift_dir.exists())
        self.assertFalse(hermes_dir.exists())
        self.assertFalse(ext_dir.exists())

        remaining = json.loads(ext_json.read_text(encoding="utf-8"))
        self.assertEqual(remaining, [{"identifier": {"id": "other.ext"}}])

    def test_script_structure_and_menu_invariants(self) -> None:
        content = INSTALL_SH.read_text(encoding="utf-8")
        required_snippets = [
            'SCRIPT_DIR="$(cd "$(dirname',
            "provide_file()",
            'cp "$SCRIPT_DIR/$src_name"',
            "--connect-timeout 5",
            'log "aborted."',
            "ALL)",
            'items=("ALL")',
            'for h in "${DETECTED[@]}"',
            'items+=("$(host_label "$h")")',
            'items+=("QUIT")',
            '"Hermes Agent") echo "hermes" ;;',
            "progress_start()",
            "progress_done()",
            "heading()",
            "run_with_timeout()",
            "adapters/vscode/icon.png",
            "exec 3</dev/tty",
        ]
        for snippet in required_snippets:
            self.assertIn(snippet, content, f"Missing expected snippet in install.sh: {snippet}")
        self.assertNotIn("setup_api_key", content)
        self.assertNotIn("openrouter", content)


if __name__ == "__main__":
    unittest.main()
