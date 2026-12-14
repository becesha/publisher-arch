#!/usr/bin/env python3
"""One-way export of a tagged personal repository into its public copy.

Usage (from the publisher root):
  python3 engine/export.py <target> <ref>                          dry run: build stage/<target>/, write the file list
  python3 engine/export.py <target> <ref> --commit MSG [--tag T]   host only: build repos/<target>/, scan, commit (and tag)

The dry run never touches repos/: in a Claude Code session repos/ is read-only
(deny rules become sandbox write limits), which also keeps every git write in
the public copies out of Claude's reach (T14, T19).

Files come from git objects at <ref>, never from the source's working tree, so
uncommitted edits cannot leak (T2). The public copy's working tree is wiped
except .git before every run (T16). Commits carry only the identity from
project/publisher.toml, with UTC dates (T1, T9). Nothing is pushed: the owner
pushes (T14). Submodule targets are released first; their public HEAD becomes
the gitlink here (T8), and --commit refuses until that HEAD is pushed.

--commit runs on the host, outside the sandbox, so it first refuses a harness
that differs from the committed library version and a kit with uncommitted
changes to its word list, allow list, identity, targets or licences (B1, M3).
Every run writes a run id to run.txt; the scan copies it, and the handoff
accepts only a passing scan of the latest dry run (M4). The handoff passes the
full source commit, not a tag name, so the host builds what was reviewed.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone

from common import (KIT, REPOS, SAFE_GIT, STAGE, die, git, harness_problems, kit_head, kit_problems, lines, load_publisher,
                    load_target, log_dir)


def tracked(src, ref):
    """path -> mode for every blob at ref; gitlinks of the source are skipped."""
    out = git("ls-tree", "-r", "-z", ref, cwd=src).decode()
    files = {}
    for entry in filter(None, out.split("\0")):
        meta, path = entry.split("\t", 1)
        mode, kind, _ = meta.split()
        if kind == "blob":
            files[path] = mode
    return files


def tree_files(root):
    return {str(p.relative_to(root)): p for p in root.rglob("*") if p.is_file()} if root.exists() else {}


def strip_line(text, pattern, window):
    """Remove the first line matching pattern within the first `window` lines, and one blank line after it."""
    rx = re.compile(pattern)
    ls = text.split("\n")
    for i, line in enumerate(ls[:window]):
        if rx.match(line):
            del ls[i]
            if i < len(ls) and not ls[i].strip():
                del ls[i]
            break
    return "\n".join(ls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("ref")
    ap.add_argument("--commit", metavar="MESSAGE")
    ap.add_argument("--tag")
    a = ap.parse_args()

    pub = load_publisher()
    cfg = load_target(a.target)
    src, tdir = cfg["_src"], cfg["_dir"]
    if a.commit:
        probs = harness_problems() + kit_problems()
        for s in cfg.get("submodule", []):
            d = REPOS / s["target"]
            head = git("rev-parse", "HEAD", cwd=d).decode().strip()
            r = subprocess.run([*SAFE_GIT, "rev-parse", "--verify", "-q", "refs/remotes/origin/main"], cwd=d,
                               capture_output=True, text=True)
            if r.stdout.strip() != head:
                probs.append(f"submodule target {s['target']}: its HEAD is not pushed (or not fetched): "
                             f"push it first, then git -C repos/{s['target']} fetch origin")
        last = KIT / "log" / a.target / "run.txt"
        last_run = dict(l.split("=", 1) for l in last.read_text().splitlines() if "=" in l) if last.exists() else {}
        if last_run.get("kit") != kit_head():
            probs.append(f"the kit changed since the reviewed dry run (kit {last_run.get('kit')} then, {kit_head()} now): "
                         "ask Claude to prepare again")
        if probs:
            die("not committing:\n  " + "\n  ".join(probs))
    dst = (REPOS if a.commit else STAGE) / a.target
    full = git("rev-parse", f"{a.ref}^{{commit}}", cwd=src).decode().strip()
    sha = full[:7]
    blobs = tracked(src, a.ref)

    mode = cfg["source"].get("files", "manifest")
    if mode == "manifest":
        wanted = lines(tdir / "manifest.txt")
        missing = [p for p in wanted if p not in blobs]
        if missing:
            die("manifest lists files absent at ref:\n  " + "\n  ".join(missing))
        dirs = {p.rsplit("/", 1)[0] for p in wanted if "/" in p}
        left = sorted(p for p in blobs if p not in wanted and "/" in p and p.rsplit("/", 1)[0] in dirs)
    elif mode == "all-tracked":
        wanted, left = sorted(blobs), []
    else:
        die(f"source.files must be 'manifest' or 'all-tracked', not {mode!r}")

    lang = cfg.get("language", {})
    drop = tuple(lang.get("drop_suffixes", []))
    dropped = [p for p in wanted if drop and p.endswith(drop)]
    wanted = [p for p in wanted if p not in dropped]
    strip_rx = lang.get("strip_line_regex")
    strip_window = lang.get("strip_line_window", 8)
    keep_rx = re.compile(lang["keep_under_regex"]) if lang.get("keep_under_regex") else None

    over = tree_files(tdir / "overlay")
    lic = tree_files(KIT / "licenses") if cfg.get("licenses", True) else {}

    dst.mkdir(parents=True, exist_ok=True)
    held = False         # a .gitmodules the sandbox mounted over at session start (v1.0.3)
    for item in dst.iterdir():
        if item.name == ".git":
            continue
        try:
            shutil.rmtree(item) if item.is_dir() and not item.is_symlink() else item.unlink()
        except OSError as e:
            if item.name != ".gitmodules":
                raise
            held = True
            print(f"  stage .gitmodules held by the sandbox ({e.strerror}): left in place")

    final = {}
    for p in wanted:
        if p in over:
            continue
        data = git("show", f"{a.ref}:{p}", cwd=src)
        if strip_rx and p.endswith(".md") and not (keep_rx and keep_rx.search(p)):
            data = strip_line(data.decode("utf-8"), strip_rx, strip_window).encode("utf-8")
        out = dst / p
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        out.chmod(0o755 if blobs[p] == "100755" else 0o644)
        final[p] = f"source@{sha}"
    for group, files in (("overlay", over), ("license", lic)):
        for p, f in files.items():
            out = dst / p
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, out)
            out.chmod(0o644)
            final[p] = group

    subs = cfg.get("submodule", [])
    if subs:
        text = "".join(f'[submodule "{s["path"]}"]\n\tpath = {s["path"]}\n\turl = {s["url"]}\n' for s in subs)
        final[".gitmodules"] = "generated"
        try:
            if held:         # a write may land in /dev/null and look like success
                raise OSError("held by the sandbox")
            (dst / ".gitmodules").write_text(text)
        except OSError:      # the Claude Code sandbox may mount over .gitmodules (open question 2)
            final[".gitmodules"] = "generated-host"
            print("  .gitmodules not writable here: the host commit step writes it")

    logs = log_dir(a.target)
    (logs / "files.txt").write_text("".join(f"{p}\n" for p in sorted(final)))
    (logs / "sources.txt").write_text("".join(f"{p}\t{s}\n" for p, s in sorted(final.items())))
    (logs / "left-home.txt").write_text("".join(f"{p}\n" for p in left))
    (logs / "run.txt").write_text(f"target={a.target}\nrun={uuid.uuid4().hex[:12]}\nref={a.ref}\n"
                                  f"source_commit={full}\nkit={kit_head()}\nmode={'commit' if a.commit else 'dry-run'}\n"
                                  f"tag={a.tag or ''}\n")
    print(f"{a.target}: {len(final)} files from source@{sha} ({a.ref})")
    print(f"  from git: {sum(1 for s in final.values() if s.startswith('source@'))}, overlay: {len(over)}, licences: {len(lic)}")
    if dropped:
        print(f"  dropped by the language rule: {len(dropped)}")
    if left:
        print(f"  tracked files in whitelisted folders left home: {len(left)} (log/{a.target}/left-home.txt)")

    if not a.commit:
        print(f"dry run into stage/{a.target}/: nothing committed. Next: python3 engine/scan.py {a.target}")
        return

    scan = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "scan.py"), a.target,
                           "--where", "repos", *(["--tag", a.tag] if a.tag else [])])
    if scan.returncode != 0:
        die("scan failed: not committing")
    ident = pub["identity"]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    env = {**os.environ,
           "GIT_AUTHOR_NAME": ident["name"], "GIT_AUTHOR_EMAIL": ident["email"],
           "GIT_COMMITTER_NAME": ident["name"], "GIT_COMMITTER_EMAIL": ident["email"],
           "GIT_AUTHOR_DATE": now, "GIT_COMMITTER_DATE": now}
    if not (dst / ".git").exists():
        git("init", "-q", "-b", "main", cwd=dst)
    git("add", "-A", cwd=dst)
    for s in subs:
        head = git("rev-parse", "HEAD", cwd=REPOS / s["target"]).decode().strip()
        git("update-index", "--add", "--cacheinfo", f"160000,{head},{s['path']}", cwd=dst)
        print(f"  gitlink {s['path']} -> public {s['target']}@{head[:7]}")
    git("-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
        "commit", "-q", "-m", a.commit, cwd=dst, env=env)
    if a.tag:
        git("-c", "tag.gpgsign=false", "tag", "-a", a.tag, "-m", a.commit, cwd=dst, env=env)
    print(git("log", "-1", "--format=%h %an <%ae> %ad | %s", cwd=dst).decode().strip())
    print(f"Next, the owner on the host: git -C repos/{a.target} push origin main" + (f" {a.tag}" if a.tag else ""))


if __name__ == "__main__":
    main()
