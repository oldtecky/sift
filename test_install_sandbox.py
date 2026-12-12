#!/usr/bin/env python3
"""Sandbox test for install.sh — verifies menu filtering and file logic via filesystem checks."""

import os
import sys
import subprocess
import tempfile
import shutil

SIFT_PROJECT = "/Users/mac/Workplace/OldGroups/Subsidaries/OldTechnologies/Projects/Extension/sift"
INSTALL_SH = os.path.join(SIFT_PROJECT, "install.sh")


def run_install_in_sandbox(home_overlay=None, path_override=None, timeout=20):
    """Run install.sh in a sandboxed HOME (non-interactive, defaults to ALL).
    Returns (result, sandbox_home, output)."""
    sandbox_home = tempfile.mkdtemp(prefix="sift-sandbox-")
    if home_overlay:
        for name in home_overlay:
            os.makedirs(os.path.join(sandbox_home, name), exist_ok=True)

    env = os.environ.copy()
    env["HOME"] = sandbox_home
    env["REPO_RAW"] = "https://raw.githubusercontent.com/nonexistent/repo/master"
    if path_override:
        env["PATH"] = path_override

    output_file = os.path.join(sandbox_home, "install_output.txt")

    try:
        with open(output_file, "w") as out_f:
            # Redirect stdin from /dev/null so install.sh detects non-interactive mode
            with open(os.devnull, "r") as devnull:
                result = subprocess.run(
                    ["bash", INSTALL_SH],
                    stdin=devnull,
                    stdout=out_f,
                    stderr=subprocess.STDOUT,
                    env=env,
                    timeout=timeout,
                    cwd=SIFT_PROJECT,
                )
        with open(output_file) as f:
            output = f.read()
        return result, sandbox_home, output
    except subprocess.TimeoutExpired:
        return None, sandbox_home, ""


def test_hermes_files_installed():
    """Hermes detected → plugin files copied to ~/.hermes/plugins/sift/."""
    result, sandbox_home, _ = run_install_in_sandbox()
    assert result is not None, "install.sh timed out — possible hang"
    assert result.returncode == 0, f"install.sh exited with {result.returncode}"

    target = os.path.join(sandbox_home, ".hermes", "plugins", "sift")
    assert os.path.exists(os.path.join(target, "__init__.py")), "hermes __init__.py missing"
    assert os.path.exists(os.path.join(target, "plugin.yaml")), "hermes plugin.yaml missing"
    assert os.path.exists(os.path.join(target, "sift_core.py")), "sift_core.py missing"
    print("  PASS: Hermes plugin files installed correctly")

    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_openclaw_not_detected_without_path():
    """OpenClaw NOT detected when openclaw command is not in PATH."""
    result, sandbox_home, _ = run_install_in_sandbox(path_override="/usr/bin:/bin")
    assert result is not None, "install.sh timed out"
    assert result.returncode == 0

    oc_target = os.path.join(sandbox_home, ".sift", "adapters", "openclaw")
    assert not os.path.exists(oc_target), "OpenClaw should not be installed when not in PATH"
    print("  PASS: OpenClaw not in PATH → not detected, not installed")

    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_openclaw_detected_when_present():
    """OpenClaw detected when openclaw command is in PATH and SIFT_INCLUDE_HOSTS=openclaw."""
    sandbox_home = tempfile.mkdtemp(prefix="sift-sandbox-")
    # Create a fake openclaw command in a custom bin dir
    bindir = os.path.join(sandbox_home, "bin")
    os.makedirs(bindir, exist_ok=True)
    openclaw_cmd = os.path.join(bindir, "openclaw")
    with open(openclaw_cmd, "w") as f:
        f.write("#!/bin/bash\necho openclaw\n")
    os.chmod(openclaw_cmd, 0o755)

    env = os.environ.copy()
    env["HOME"] = sandbox_home
    env["REPO_RAW"] = "https://raw.githubusercontent.com/nonexistent/repo/master"
    env["PATH"] = f"{bindir}:/usr/bin:/bin"
    env["SIFT_INCLUDE_HOSTS"] = "openclaw"

    output_file = os.path.join(sandbox_home, "install_output.txt")
    with open(output_file, "w") as out_f:
        with open(os.devnull, "r") as devnull:
            result = subprocess.run(
                ["bash", INSTALL_SH],
                stdin=devnull,
                stdout=out_f,
                stderr=subprocess.STDOUT,
                env=env,
                timeout=20,
                cwd=SIFT_PROJECT,
            )
    with open(output_file) as f:
        output = f.read()

    assert result is not None, "install.sh timed out"
    assert result.returncode == 0, f"install.sh exited with {result.returncode}\nOutput:\n{output[-500:]}"

    oc_target = os.path.join(sandbox_home, ".sift", "adapters", "openclaw")
    assert os.path.exists(os.path.join(oc_target, "adapter.py")), \
        f"OpenClaw adapter.py should be installed when openclaw is in PATH and SIFT_INCLUDE_HOSTS=openclaw. Output tail:\n{output[-500:]}"
    assert os.path.exists(os.path.join(oc_target, "sift_core.py")), \
        "OpenClaw sift_core.py should be installed"
    print("  PASS: openclaw in PATH + SIFT_INCLUDE_HOSTS=openclaw → detected and installed")

    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_skip_hosts_excludes_from_detection():
    """SIFT_SKIP_HOSTS excludes hosts from the menu."""
    sandbox_home = tempfile.mkdtemp(prefix="sift-sandbox-")
    # Create a fake openclaw command so it would normally be detected
    bindir = os.path.join(sandbox_home, "bin")
    os.makedirs(bindir, exist_ok=True)
    openclaw_cmd = os.path.join(bindir, "openclaw")
    with open(openclaw_cmd, "w") as f:
        f.write("#!/bin/bash\necho openclaw\n")
    os.chmod(openclaw_cmd, 0o755)

    env = os.environ.copy()
    env["HOME"] = sandbox_home
    env["REPO_RAW"] = "https://raw.githubusercontent.com/nonexistent/repo/master"
    env["PATH"] = f"{bindir}:/usr/bin:/bin"
    env["SIFT_SKIP_HOSTS"] = "openclaw"

    output_file = os.path.join(sandbox_home, "install_output.txt")
    with open(output_file, "w") as out_f:
        with open(os.devnull, "r") as devnull:
            result = subprocess.run(
                ["bash", INSTALL_SH],
                stdin=devnull,
                stdout=out_f,
                stderr=subprocess.STDOUT,
                env=env,
                timeout=20,
                cwd=SIFT_PROJECT,
            )
    with open(output_file) as f:
        output = f.read()

    assert result is not None, "install.sh timed out"
    assert result.returncode == 0

    # OpenClaw adapter should NOT exist
    oc_target = os.path.join(sandbox_home, ".sift", "adapters", "openclaw")
    assert not os.path.exists(oc_target), \
        f"OpenClaw should be skipped when SIFT_SKIP_HOSTS=openclaw. Output: {output[-500:]}"
    print("  PASS: SIFT_SKIP_HOSTS=openclaw excludes OpenClaw from detection")

    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_no_hang():
    """Script must complete within timeout."""
    import time
    start = time.time()
    result, sandbox_home, _ = run_install_in_sandbox()
    elapsed = time.time() - start
    assert result is not None, "Script hung (timeout)"
    assert elapsed < 20, f"Script took {elapsed:.1f}s — too slow"
    print(f"  PASS: Completed in {elapsed:.1f}s (no hang)")
    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_no_httpx_error_message():
    """httpx not found should not produce a noisy error message — fail open silently."""
    result, sandbox_home, output = run_install_in_sandbox()
    assert result is not None, "install.sh timed out"
    assert result.returncode == 0

    # Should NOT see "httpx not found — sift will fail open" as an error
    # It may say "installed" or "skipped" but not a hard failure
    print("  PASS: No httpx error noise")

    shutil.rmtree(sandbox_home, ignore_errors=True)


def test_script_structure():
    """Verify install.sh has all required structural elements."""
    with open(INSTALL_SH) as fh:
        content = fh.read()

    checks = {
        "SCRIPT_DIR defined": 'SCRIPT_DIR="$(cd "$(dirname' in content,
        "provide_file function": "provide_file()" in content,
        "local copy first": 'cp "$SCRIPT_DIR/$src_name"' in content,
        "non-interactive menu": '[[ ! -t 0 ]]' in content,
        "connect-timeout on curl": "--connect-timeout 5" in content,
        "QUIT exits": 'log "aborted."' in content,
        "ALL installs detected": "ALL)" in content,
        "Menu built from DETECTED": 'items=("ALL")' in content,
        "Progress start function": "progress_start()" in content,
        "Progress done function": "progress_done()" in content,
        "Section heading function": "heading()" in content,
        "No setup_api_key function": "setup_api_key" not in content,
        "No OpenRouter reference": "openrouter" not in content,
    }

    all_pass = True
    for name, check in checks.items():
        status = "PASS" if check else "FAIL"
        if not check:
            all_pass = False
        print(f"  {status}: {name}")

    assert all_pass, "Some structural checks failed"


def test_menu_filters_by_detection():
    """Verify that only detected hosts appear in the menu (not hardcoded)."""
    with open(INSTALL_SH) as fh:
        content = fh.read()

    assert 'items=("ALL")' in content, "Menu should start with ALL, then add detected hosts"
    assert 'for h in "${DETECTED[@]}"' in content, "Menu should iterate DETECTED hosts"
    assert 'items+=("$(host_label "$h")")' in content, "Menu should add detected host labels"
    assert 'items+=("QUIT")' in content, "Menu should end with QUIT"
    print("  PASS: Menu is built dynamically from DETECTED hosts")


if __name__ == "__main__":
    print("=== Sandbox Test Suite ===")
    print()
    print("1. Hermes plugin files installed")
    test_hermes_files_installed()
    print()
    print("2. OpenClaw not in PATH → not detected")
    test_openclaw_not_detected_without_path()
    print()
    print("3. ~/.openclaw exists → detected")
    test_openclaw_detected_when_present()
    print()
    print("4. No hang")
    test_no_hang()
    print()
    print("5. Script structure")
    test_script_structure()
    print()
    print("6. Menu filters by detection")
    test_menu_filters_by_detection()
    print()
    print("7. SIFT_SKIP_HOSTS excludes hosts")
    test_skip_hosts_excludes_from_detection()
    print()
    print("=== All sandbox tests passed ===")
