#!/usr/bin/env python3
"""Host check before the owner runs any other host step (B1, N1; recheck 2, 2026-12-14).

Usage (host, from the publisher folder):  python3 engine/preflight.py [--configs-only]
--configs-only: steps 1 and 2 only, before the owner commits a kit change himself.

1. Checks the git config git itself would use in the harness and in the kit: .git must be a
   plain folder without commondir; `git config --list` (system, global and environment config
   off; reading runs nothing) must show only .git/config and only a short list of keys
   (no filters, fsmonitor, include, sshCommand, ...). v1.0.1, final review M3.
2. The kit's hooks folder must equal project-seed/.githooks (names, bytes, exec bits; missing fails).
3. Then, with git: fetches the hub's library (`upstream`, a local path) and refuses a harness
   with uncommitted changes or an engine that differs from upstream/main, and a kit with
   uncommitted or hidden changes to the word list, allow list, identity, targets or licences.
Prints "preflight: ok" and exits 0, or lists the problems and exits 1.
"""
import sys

from common import HARNESS, KIT, SAFE_GIT, config_problems, harness_problems, hooks_problems, kit_problems
import subprocess


def main():
    probs = config_problems(HARNESS) + config_problems(KIT) + hooks_problems()
    if "--configs-only" in sys.argv[1:]:
        pass
    elif not probs:
        r = subprocess.run([*SAFE_GIT, "fetch", "-q", "upstream"], cwd=HARNESS, capture_output=True, text=True)
        if r.returncode != 0:
            probs.append("git fetch upstream failed: " + r.stderr.strip())
        probs += harness_problems() + kit_problems()
    if probs:
        print("preflight: STOP\n  " + "\n  ".join(probs))
        sys.exit(1)
    if "--configs-only" in sys.argv[1:]:
        print("preflight: ok (git configs and kit hooks clean; harness and kit commits not checked)")
    else:
        print("preflight: ok (harness = hub library, kit committed, git configs and hooks clean)")


if __name__ == "__main__":
    main()
