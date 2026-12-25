#!/usr/bin/env python3
"""Environment & privacy health check for agent-career-kit.

100% Python 3.10+ stdlib. Works cleanly in both Git repositories and
downloaded ZIP folders (Local-Only Mode).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PRIVATE_DIR = REPO_ROOT / "private"
HOOKS_DIR = REPO_ROOT / ".githooks"


def _run_git(args: list[str]) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def detect_browser() -> dict[str, Any]:
    """Detect system Chrome, Edge, or Chromium for zero-install PDF rendering."""
    candidates: list[str] = []
    system = platform.system()

    for cmd in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "msedge",
        "microsoft-edge",
        "chrome",
    ):
        found = shutil.which(cmd)
        if found:
            candidates.append(found)

    if system == "Windows":
        program_files = [
            os.environ.get("PROGRAMFILES", ""),
            os.environ.get("PROGRAMFILES(X86)", ""),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        rel_paths = [
            Path("Google/Chrome/Application/chrome.exe"),
            Path("Microsoft/Edge/Application/msedge.exe"),
            Path("Chromium/Application/chrome.exe"),
        ]
        for base in program_files:
            if not base:
                continue
            for rel in rel_paths:
                full = Path(base) / rel
                if full.is_file():
                    candidates.append(str(full))
    elif system == "Darwin":
        mac_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
        for p in mac_paths:
            if Path(p).is_file():
                candidates.append(p)
    else:
        linux_paths = [
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/usr/bin/microsoft-edge",
            "/snap/bin/chromium",
        ]
        for p in linux_paths:
            if Path(p).is_file():
                candidates.append(p)

    # Deduplicate preserving order
    unique = list(dict.fromkeys(candidates))
    return {
        "available": bool(unique),
        "primary": unique[0] if unique else None,
        "detected_count": len(unique),
    }


def detect_optional_tools() -> dict[str, bool]:
    """Check optional power-user tools without requiring any of them."""
    return {
        "rendercv": bool(shutil.which("rendercv") or importlib.util.find_spec("rendercv")),
        "python_jobspy": bool(importlib.util.find_spec("jobspy")),
        "himalaya": bool(shutil.which("himalaya")),
        "agent_browser": bool(shutil.which("agent-browser")),
    }


def check_git_and_privacy() -> dict[str, Any]:
    """Inspect Git state, configure hooksPath automatically, and flag privacy risks."""
    git_dir = REPO_ROOT / ".git"
    warnings: list[str] = []

    if not git_dir.exists():
        return {
            "mode": "local_only",
            "status": "SAFE: Local-Only Mode",
            "hooks_configured": False,
            "private_gitignored": True,
            "remotes": [],
            "warnings": [],
        }

    hooks_configured = False
    if HOOKS_DIR.is_dir():
        rc, _, _ = _run_git(["config", "core.hooksPath", ".githooks"])
        hooks_configured = rc == 0
        if not hooks_configured:
            warnings.append("Could not automatically set git core.hooksPath to .githooks.")

    # Verify private/ is ignored
    rc_ign, _, _ = _run_git(["check-ignore", "-q", "private/profile.json"])
    private_gitignored = rc_ign == 0
    if not private_gitignored:
        warnings.append("WARNING: private/profile.json is NOT ignored by .gitignore!")

    # Inspect configured remotes
    rc_rem, rem_out, _ = _run_git(["remote", "-v"])
    remotes: list[str] = []
    if rc_rem == 0 and rem_out:
        seen: set[str] = set()
        for line in rem_out.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                entry = f"{parts[0]} -> {parts[1]}"
                if entry not in seen:
                    seen.add(entry)
                    remotes.append(entry)

    # Warn loudly if a remote looks like a public/upstream repo or non-local host
    for rem in remotes:
        lower = rem.lower()
        if "github.com" in lower or "gitlab.com" in lower or "bitbucket.org" in lower:
            warnings.append(
                f"PRIVACY CHECK: Remote detected ({rem}). Ensure this repository is PRIVATE "
                "and never push personal files outside private/."
            )

    status = "SAFE: Git Protected" if not warnings else "WARNING: Review Privacy Alerts"
    return {
        "mode": "git",
        "status": status,
        "hooks_configured": hooks_configured,
        "private_gitignored": private_gitignored,
        "remotes": remotes,
        "warnings": warnings,
    }


def create_launchers() -> list[str]:
    """Create double-click desktop launchers for the local career tracker dashboard."""
    created: list[str] = []
    system = platform.system()

    if system == "Windows":
        bat_path = REPO_ROOT / "Open Career Tracker.bat"
        bat_content = (
            "@echo off\r\n"
            "cd /d \"%~dp0\"\r\n"
            "where python >nul 2>nul\r\n"
            "if %errorlevel%==0 (\r\n"
            "  python dashboard.py\r\n"
            ") else (\r\n"
            "  py -3 dashboard.py\r\n"
            ")\r\n"
            "if %errorlevel% neq 0 pause\r\n"
        )
        bat_path.write_text(bat_content, encoding="utf-8")
        created.append(bat_path.name)
    else:
        cmd_path = REPO_ROOT / "Open Career Tracker.command"
        cmd_content = (
            "#!/usr/bin/env bash\n"
            "cd \"$(dirname \"$0\")\"\n"
            "if command -v python3 >/dev/null 2>&1; then\n"
            "  exec python3 dashboard.py\n"
            "else\n"
            "  exec python dashboard.py\n"
            "fi\n"
        )
        cmd_path.write_text(cmd_content, encoding="utf-8")
        try:
            mode = cmd_path.stat().st_mode
            cmd_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass
        created.append(cmd_path.name)

    return created


def run_doctor(create_launchers_flag: bool = False) -> dict[str, Any]:
    """Run all local health, privacy, and workspace state checks."""
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)

    py_ver = sys.version_info
    python_ok = (py_ver.major, py_ver.minor) >= (3, 10)

    privacy = check_git_and_privacy()
    browser = detect_browser()
    optional_tools = detect_optional_tools()

    profile_exists = (PRIVATE_DIR / "profile.json").is_file()
    preferences_exists = (PRIVATE_DIR / "preferences.json").is_file()
    tracker_exists = (PRIVATE_DIR / "tracker.csv").is_file()
    learned_answers_exists = (PRIVATE_DIR / "learned-answers.json").is_file()

    launcher_name = (
        "Open Career Tracker.bat"
        if platform.system() == "Windows"
        else "Open Career Tracker.command"
    )
    launcher_path = REPO_ROOT / launcher_name
    launchers_created: list[str] = []
    if create_launchers_flag or not launcher_path.is_file():
        launchers_created = create_launchers()

    return {
        "ok": python_ok and privacy["private_gitignored"],
        "python": {
            "version": f"{py_ver.major}.{py_ver.minor}.{py_ver.micro}",
            "supported": python_ok,
            "minimum_required": "3.10",
        },
        "platform": platform.system(),
        "privacy": privacy,
        "workspace": {
            "private_dir_ready": PRIVATE_DIR.is_dir(),
            "profile_exists": profile_exists,
            "preferences_exists": preferences_exists,
            "learned_answers_exists": learned_answers_exists,
            "tracker_exists": tracker_exists,
            "recommended_action": "resume_session" if profile_exists else "start_onboarding_phase_0",
        },
        "pdf_browser": browser,
        "optional_tools": optional_tools,
        "launchers": {
            "expected": launcher_name,
            "exists": launcher_path.is_file(),
            "created_this_run": launchers_created,
        },
    }


def print_human(report: dict[str, Any]) -> None:
    print("Agent Career Kit — Workspace Health Check")
    print("=" * 44)
    py = report["python"]
    print(f"Python:        {py['version']} ({'OK' if py['supported'] else 'UPGRADE NEEDED >= 3.10'})")
    priv = report["privacy"]
    print(f"Privacy Mode:  {priv['status']} ({priv['mode']})")
    if priv["mode"] == "git":
        print(f"Git Hooks:     {'Configured (.githooks)' if priv['hooks_configured'] else 'Not configured'}")
        print(f"Private Guard: {'Ignored by .gitignore' if priv['private_gitignored'] else 'NOT IGNORED!'}")
    ws = report["workspace"]
    print(
        f"Profile State: {'Ready (returning user)' if ws['profile_exists'] else 'Not set up yet (ready for Phase 0 onboarding)'}"
    )
    br = report["pdf_browser"]
    print(f"PDF Renderer:  {'Ready (system Chromium/Chrome/Edge detected)' if br['available'] else 'Not found (install Chrome/Edge for local PDF export)'}")
    opt = report["optional_tools"]
    enabled = [k for k, v in opt.items() if v]
    print(f"Optional Tools: {', '.join(enabled) if enabled else 'None installed (not required)'}")
    if priv["warnings"]:
        print("\nWarnings:")
        for w in priv["warnings"]:
            print(f"  ! {w}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify agent-career-kit local environment and privacy safeguards."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )
    parser.add_argument(
        "--create-launchers",
        action="store_true",
        help="Create or refresh double-click desktop launcher scripts.",
    )
    args = parser.parse_args()

    report = run_doctor(create_launchers_flag=args.create_launchers)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human(report)

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
