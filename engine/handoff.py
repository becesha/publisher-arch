#!/usr/bin/env python3
"""Write the handoff for the owner after a prepared release (T14, T19).

Usage: python3 engine/handoff.py <target> --tag T [--message M]

The publisher never commits, tags, pushes or touches GitHub. After a dry run
whose scan passed, this script writes project/log/<target>/handoff.md: the
steps the owner does by hand, with every command generated from the target
config, so no command is retyped by Claude. Layers are labelled: browser
(GitHub web), host (the owner's terminal, outside the Claude Code sandbox).

Refuses unless: the latest dry run's scan passed (same run id, scanned in
stage/), the harness is the committed library version, the kit has no
uncommitted word-list, allow-list, identity, target or licence changes, and the
commit message and tag carry no private word or personal path (B1, M3, M4, L2).
The first host step checks the harness again, because this file is written in
a folder Claude can write: the owner reads the commands before running them.
"""
import argparse
import re
import sys

from common import KIT, ROOT, REPOS, die, harness_problems, kit_head, kit_problems, lines, load_target, log_dir, text_leaks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--message")
    a = ap.parse_args()

    cfg = load_target(a.target)
    logs = log_dir(a.target)
    run = dict(l.split("=", 1) for l in (logs / "run.txt").read_text().splitlines() if "=" in l)
    scan_lines = (logs / "scan.txt").read_text().splitlines() if (logs / "scan.txt").exists() else ["", ""]
    scan, scan_run = scan_lines[0], dict(kv.split("=", 1) for kv in scan_lines[1].split() if "=" in kv)
    if not re.search(r" 0 failures", scan):
        die(f"the last scan of {a.target} did not pass ({scan or 'no scan'}): no handoff")
    if run.get("mode") != "dry-run" or scan_run.get("run") != run.get("run") or scan_run.get("where") != "stage":
        die("the passing scan does not belong to the latest dry run in stage/: export and scan again")
    msg = a.message or f"{a.target} {a.tag}"
    probs = harness_problems() + kit_problems()
    priv = [w.lower() for w in lines(KIT / "private-words.txt")]
    for label, text in (("commit message", msg), ("tag", a.tag)):
        for kind in text_leaks(text, priv):
            probs.append(f"{kind} in the {label}")
    if probs:
        die("no handoff:\n  " + "\n  ".join(probs))
    url = cfg["public"]["url"]
    m = re.match(r"https://github\.com/([^/]+)/([^/]+?)(\.git)?$", url)
    if not m:
        die(f"public.url is not a GitHub https URL: {url}")
    owner, repo = m.group(1), m.group(2)
    first = not (REPOS / a.target / ".git").exists()
    key = f"~/.ssh/deploy_{repo}"
    subs = [s["target"] for s in cfg.get("submodule", [])]
    q = lambda s: "'" + s.replace("'", "'\\''") + "'"

    out = [f"# Handoff: {a.target} {a.tag}", "",
           f"Prepared from source ref `{run.get('ref')}`, commit `{run.get('source_commit')}`; kit `{kit_head()}`. "
           f"Scan: {scan}.",
           "Claude has not committed, tagged or pushed anything. Every step below is yours.",
           "This file sits in a folder Claude can write: read each command before you run it. Every command "
           "runs from the publisher folder and touches only `repos/`, `checks/` and GitHub.", ""]
    if subs:
        out += ["**Order:** these submodule targets must be pushed first, at the version this copy points to: "
                + ", ".join(f"`{s}`" for s in subs) + ".", ""]
    n = 0

    def step(layer, title, cmds=None, note=None):
        nonlocal n
        n += 1
        out.append(f"{n}. **{title}** ({layer})")
        if note:
            out.append(f"   {note}")
        if cmds:
            out.append("   ```bash")
            out.extend(f"   {c}" for c in cmds)
            out.append("   ```")

    step("host", "Preflight: harness = the hub's library, kit committed, git configs and hooks clean (stop unless it says ok)",
         [f"cd {q(str(ROOT))}", "python3 engine/preflight.py"])
    if first:
        step("browser", "Check the account email setting",
             note="https://github.com/settings/emails: \"Keep my email addresses private\" and \"Block command line "
                  "pushes that expose my email\" are on (T1).")
        step("browser", "Create the repository",
             note=f"https://github.com/new: owner `{owner}`, name `{repo}`, **Private**, no README, licence or .gitignore.")
        step("host", "Make a deploy key for this repository only",
             [f'ssh-keygen -t ed25519 -f {key} -N "" -C "deploy {repo}"', f"cat {key}.pub"])
        step("browser", "Add the key",
             note=f"https://github.com/{owner}/{repo}/settings/keys: Add deploy key, paste the `.pub` line, tick Allow write access.")
    if subs:
        step("host", "Check that the submodule targets are pushed (export refuses otherwise)",
             [f"git -C repos/{s} fetch -q origin && git -C repos/{s} status -sb | head -1" for s in subs])
    step("host", "Commit and tag the prepared copy (checks the harness and the kit, scans again with gitleaks)",
         [f"python3 engine/export.py {a.target} {run.get('source_commit')} --commit {q(msg)} --tag {a.tag}"])
    if first:
        step("host", "Connect the copy to GitHub",
             [f"git -C repos/{a.target} remote add origin git@github.com:{owner}/{repo}.git",
              f'git -C repos/{a.target} config core.sshCommand "ssh -i {key} -o IdentitiesOnly=yes"'])
    step("host", "Push", [f"git -C repos/{a.target} push -u origin main {a.tag}"])
    if first:
        step("browser", "Look before it goes public",
             note=f"https://github.com/{owner}/{repo}: README renders, diagrams render, nothing personal. "
                  "Then Settings > Change visibility > Public; Settings > Advanced Security: enable "
                  "Private vulnerability reporting, check that push protection is on.")
    step("host", "Clone check (needs the repository public, or skip until it is)",
         [f"python3 engine/check_clone.py {a.target}"])
    out += ["", "When done, tell Claude in the chat (\"запушил\"), with the clone check result: it writes the line in "
            "`project/log/releases.md`."]
    (logs / "handoff.md").write_text("\n".join(out) + "\n")
    print(f"handoff written: project/log/{a.target}/handoff.md ({'first publication' if first else 'new version'}, {n} steps)")


if __name__ == "__main__":
    main()
