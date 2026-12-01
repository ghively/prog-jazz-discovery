#!/usr/bin/env python3
"""Shim to run the script from the letta-music-agent repository."""
import os
import sys
import subprocess
from pathlib import Path

SHIM_DIR = Path(__file__).resolve().parent
SCRIPT_NAME = Path(__file__).name

repo_path = os.environ.get("LMA_REPO")
if not repo_path:
    candidates = [
        "/workspace/projects/letta-music-agent",
        "/home/ghively/projects/letta-music-agent"
    ]
    for c in candidates:
        if Path(c).is_dir():
            repo_path = c
            break

if not repo_path or not Path(repo_path).is_dir():
    print(f"ERROR: letta-music-agent repo not found. Cannot run {SCRIPT_NAME}.", file=sys.stderr)
    sys.exit(1)

repo_script = Path(repo_path) / "site" / SCRIPT_NAME
if not repo_script.exists():
    print(f"ERROR: Repo script not found: {repo_script}", file=sys.stderr)
    sys.exit(1)

env = os.environ.copy()
env["PD_SITE_DIR"] = str(SHIM_DIR)

cmd = [sys.executable, str(repo_script)] + sys.argv[1:]
try:
    result = subprocess.run(cmd, env=env)
    sys.exit(result.returncode)
except Exception as e:
    print(f"ERROR: Failed to run {repo_script}: {e}", file=sys.stderr)
    sys.exit(1)
