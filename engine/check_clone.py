#!/usr/bin/env python3
"""Clone check after the owner's push (T8): what GitHub serves equals what was scanned.

Usage (needs network, so on the host):  python3 engine/check_clone.py <target>

Makes an anonymous `git clone --recurse-submodules` of the target's public URL
into checks/<target>/, then compares sha256 of every file with the scanned copy
in repos/<target>/ and, for each submodule, with repos/<submodule target>/.
Also checks, in the target and each submodule (T1, T2, T9):
  every commit and tag uses only the identity from publisher.toml;
  every public commit and tag is recorded in project/log/releases.md (the new
    HEAD and its tag may be missing: Claude records them after this check);
  commit dates are UTC; rows marked "old engine" only warn.
Refuses a harness that differs from the committed library version (B1).
Empties checks/<target>/ at the end. Exit 1 on any difference.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from common import CHECKS, KIT, REPOS, SAFE_GIT, die, git, harness_problems, load_publisher, load_target


def digest(root, skip=()):
    out = {}
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if p.is_file() and rel.parts[0] != ".git" and not any(str(rel).startswith(s + "/") for s in skip):
            out[str(rel)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def compare(label, a, b, fails):
    for p in sorted(set(a) | set(b)):
        if a.get(p) != b.get(p):
            fails.append(f"{label}: {p} differs or is missing on one side")


def released(target):
    """Commits (short), tags and old-engine commits recorded for a target in releases.md."""
    commits, tags, old = set(), set(), set()
    f = KIT / "log" / "releases.md"
    for line in (f.read_text().splitlines() if f.exists() else []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 9 or cells[1] != target:
            continue
        shas = set(re.findall(r"\b[0-9a-f]{7,40}\b", cells[3]))
        commits |= shas
        if cells[4] not in ("", "none", "Tag"):
            tags.add(cells[4])
        if "old engine" in cells[8]:
            old |= shas
    return commits, tags, old


def history(repo, target, fails, warns):
    commits, tags, old = released(target)
    known = lambda h: any(h.startswith(c) for c in commits)
    head = git("rev-parse", "HEAD", cwd=repo).decode().strip()
    for line in git("log", "--all", "--format=%H %ad %cd", "--date=raw", cwd=repo).decode().splitlines():
        h, _, az, _, cz = line.split()
        if not known(h) and h != head:
            fails.append(f"{target}: public commit {h[:7]} is not in releases.md")
        if az != "+0000" or cz != "+0000":
            (warns if any(h.startswith(c) for c in old) else fails).append(
                f"{target}: commit {h[:7]} date is not UTC ({az})")
    for t in git("tag", "-l", cwd=repo).decode().split():
        at = git("rev-list", "-n", "1", t, cwd=repo).decode().strip()
        if t not in tags and at != head:
            fails.append(f"{target}: tag {t} is not in releases.md")
    if not known(head):
        warns.append(f"{target}: HEAD {head[:7]} is new: record it in releases.md")


def main():
    if len(sys.argv) != 2:
        die("usage: check_clone.py <target>")
    name = sys.argv[1]
    probs = harness_problems()
    if probs:
        die("harness check failed:\n  " + "\n  ".join(probs))
    cfg, pub = load_target(name), load_publisher()
    url = cfg["public"]["url"]
    subs = cfg.get("submodule", [])
    dest = CHECKS / name
    shutil.rmtree(dest, ignore_errors=True)
    CHECKS.mkdir(exist_ok=True)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_GLOBAL": os.devnull}
    r = subprocess.run([*SAFE_GIT, "clone", "-q", "--recurse-submodules", url, str(dest)], env=env,
                       capture_output=True, text=True)
    if r.returncode != 0:
        die(f"anonymous clone failed (private repo, or no network here):\n{r.stderr}")

    fails, warns = [], []
    compare(name, digest(dest, [s["path"] for s in subs]), digest(REPOS / name, [s["path"] for s in subs]), fails)
    for s in subs:
        compare(s["path"], digest(dest / s["path"]), digest(REPOS / s["target"]), fails)
    ident = f'{pub["identity"]["name"]} <{pub["identity"]["email"]}>'
    for repo in [dest] + [dest / s["path"] for s in subs]:
        out = git("log", "--all", "--format=%an <%ae>%n%cn <%ce>", cwd=repo).decode()
        out += git("for-each-ref", "refs/tags", "--format=%(taggername) %(taggeremail)", cwd=repo).decode()
        people = {l.strip() for l in out.split("\n")} - {""}
        for who in people - {ident}:
            fails.append(f"{repo.relative_to(CHECKS)}: identity other than the configured one in history")
    for repo, target in [(dest, name)] + [(dest / s["path"], s["target"]) for s in subs]:
        history(repo, target, fails, warns)
    head = git("rev-parse", "HEAD", cwd=dest).decode().strip()
    shutil.rmtree(dest, ignore_errors=True)
    print("\n".join("warn " + w for w in warns))
    if fails:
        print("\n".join("FAIL " + f for f in fails))
        sys.exit(1)
    print(f"clone check {name}: equal to the scanned copy, identity clean, public HEAD {head[:7]}")


if __name__ == "__main__":
    main()
