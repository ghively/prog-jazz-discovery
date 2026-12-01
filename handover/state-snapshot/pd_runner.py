#!/usr/bin/env python3
"""Thin runner for the read-only pipeline module.

The only behavioral difference: SpotifyClient.refresh() skips writing the
refreshed token back to /workspace/secrets/spotify-auth.json, which is
bind-mounted read-only in this environment. Token refresh still happens
over the network; each process refreshes on demand.
"""
import importlib.util
import pathlib
import sys

PIPELINE = "/workspace/pd-pipeline/pipeline.py"

spec = importlib.util.spec_from_file_location("pd", PIPELINE)
pd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pd)

_orig_refresh = pd.SpotifyClient.refresh


def _refresh_ro_safe(self):
    try:
        _orig_refresh(self)
    except OSError as e:
        if e.errno != 30:  # EROFS
            raise
        # keep the in-memory token; skip the read-only cache write


pd.SpotifyClient.refresh = _refresh_ro_safe

sys.argv[0] = PIPELINE
cmd = sys.argv[1] if len(sys.argv) > 1 else ""
if cmd == "scene":
    pd.cmd_scene()
elif cmd == "verify":
    pd.cmd_verify(sys.argv[sys.argv.index("--candidates") + 1] if "--candidates" in sys.argv else None)
elif cmd == "publish":
    kw = {}
    if "--week" in sys.argv:
        kw["week"] = int(sys.argv[sys.argv.index("--week") + 1])
    if "--date" in sys.argv:
        kw["date"] = sys.argv[sys.argv.index("--date") + 1]
    pd.cmd_publish(**kw)
elif cmd == "pref":
    pd.cmd_pref(sys.argv[2:])
elif cmd == "handoff":
    pd.cmd_handoff(sys.argv[sys.argv.index("--date") + 1] if "--date" in sys.argv else None)
elif cmd == "selftest":
    pd.cmd_selftest()
else:
    print(pd.__doc__)
    sys.exit(1)
