#!/usr/bin/env python3
"""Scan a public copy before it is committed or pushed.

Usage: python3 engine/scan.py <target> [--where stage|repos] [--tag T] [--allow-missing-gitleaks]
Default stage/<target>/ (the dry run); the host commit step scans repos/<target>/.
Exit 1 on any failure. The report goes to project/log/<target>/scan.txt.
A private word is reported by file and line only, never by itself (T3).

Failures:
  file list differs from the export's list (T5, T16)
  a kit file name inside the copy (T13)
  personal path, private word, email outside the allowed pattern (T3)
  private word in a file or folder name, reported by its line number in files.txt (T3)
  image or binary file (T7)
  relative Markdown link that does not resolve inside the copy (T10)
  version tag vN.N.N named in an overlay file that exists neither in the public copy,
    nor in its submodule targets, nor as the release tag (T10)
  translation without a current stamp: <!-- translation-of: X sha256: <12 hex> -->
  gitleaks findings, or gitleaks missing without --allow-missing-gitleaks (T4). gitleaks runs
    with the publisher's own .gitleaks.toml and no ignore file or inline allow comments, so a
    source cannot switch off the secret scan of its own export
Warnings: em dashes and the letter yo in Markdown, dead links in seeded templates.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import (DEFAULT_ALLOWED_EMAIL, HARNESS, KIT, KIT_FILE_NAMES, PATH_PATTERNS, REPOS, STAGE, git, lines,
                    load_publisher, load_target, log_dir)

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
LINK = re.compile(r"\]\(([^)\s]+)\)")
TAG = re.compile(r"(?<![\w.])v\d+\.\d+\.\d+(?![\w.])")
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".tif", ".tiff", ".heic", ".bmp", ".svg"}
LEGAL = {"LICENSE", "LICENSE-docs"}          # third-party legal texts: no email check (words and paths still checked)
STAMP = re.compile(r"<!-- translation-of: \S+ sha256: ([0-9a-f]{12}) -->")


def public_tags(name, cfg):
    tags = set()
    for repo in [name] + [s["target"] for s in cfg.get("submodule", [])]:
        d = REPOS / repo
        if (d / ".git").exists():
            tags |= set(git("tag", "-l", cwd=d).decode().split())
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--tag", help="the tag this release will get (counts as existing)")
    ap.add_argument("--where", choices=["stage", "repos"], default="stage")
    ap.add_argument("--allow-missing-gitleaks", action="store_true")
    a = ap.parse_args()

    pub = load_publisher()
    cfg = load_target(a.target)
    root = (STAGE if a.where == "stage" else REPOS) / a.target
    logs = log_dir(a.target)
    fails, warns = [], []
    allowed_email = re.compile(pub.get("scan", {}).get("allowed_email_regex", DEFAULT_ALLOWED_EMAIL), re.I)
    seeded = re.compile(cfg.get("scan", {}).get("seeded_regex", r"(^|/)(templates|project-seed)/"))

    priv = [w.lower() for w in lines(KIT / "private-words.txt")]

    def name(x):
        """A file name or link that holds a private word is shown by its files.txt line, never by itself (N3)."""
        if not any(w in x.lower() for w in priv):
            return x
        return f"<name with a private word, files.txt line {expected.index(x) + 1}>" if x in expected \
            else "<name with a private word>"

    files = sorted(str(p.relative_to(root)) for p in root.rglob("*")
                   if p.is_file() and p.relative_to(root).parts[0] != ".git")
    expected = (logs / "files.txt").read_text().split()
    for p in sorted(set(files) - set(expected)):
        fails.append(f"not in export list: {name(p)}")
    sources_pre = dict(l.split("\t", 1) for l in (logs / "sources.txt").read_text().splitlines() if "\t" in l)
    for p in sorted(set(expected) - set(files)):
        if sources_pre.get(p) == "generated-host":
            warns.append(f"{name(p)} is written by the host commit step, checked there")
        else:
            fails.append(f"missing from copy: {name(p)}")
    for p in files:
        if Path(p).name in KIT_FILE_NAMES and not seeded.search(p):   # empty seeds of the kit may be public
            fails.append(f"kit file name in the copy: {name(p)}")

    sources = dict(l.split("\t", 1) for l in (logs / "sources.txt").read_text().splitlines() if "\t" in l)
    allow = dict((r.split("\t", 1) + [""])[:2] for r in lines(KIT / "scan-allow.txt"))
    tags = public_tags(a.target, cfg) | ({a.tag} if a.tag else set())
    subpaths = [s["path"] for s in cfg.get("submodule", [])]

    for n, rel in enumerate(expected, 1):
        if any(w in rel.lower() for w in priv):
            fails.append(f"private word in a file or folder name: line {n} of project/log/{a.target}/files.txt")

    for rel in files:
        p = root / rel
        if p.suffix.lower() in IMAGES:
            fails.append(f"image (metadata, T7): {name(rel)}")
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            fails.append(f"binary file: {name(rel)}")
            continue
        for n, line in enumerate(text.splitlines(), 1):
            loc = f"{name(rel)}:{n}"
            low = line.lower()
            path_hits = [pat for pat in PATH_PATTERNS if re.search(pat, line)]
            word_hit = any(w in low for w in priv)
            if (path_hits or word_hit) and rel in allow:
                warns.append(f"allowed ({allow[rel]}): {loc}")
                continue
            for pat in path_hits:
                fails.append(f"personal path {pat!r}: {loc}")
            if word_hit:
                fails.append(f"private word: {loc}")
            if rel in LEGAL:
                continue
            for e in EMAIL.findall(line):
                if not allowed_email.search(e):
                    fails.append(f"email outside the allowed pattern: {loc}")
            if rel.endswith(".md") and ("—" in line or "ё" in low):
                warns.append(f"em dash or yo: {loc}")
            if sources.get(rel) == "overlay":
                for t in TAG.findall(line):
                    if t not in tags:
                        fails.append(f"tag {t} not public: {loc}")
        if not rel.endswith(".md"):
            continue
        for target in LINK.findall(text):
            if re.match(r"^(https?:|mailto:|#)", target):
                continue
            t = target.split("#", 1)[0]
            if not t:
                continue
            dest = (p.parent / t).resolve()
            inside = str(dest).startswith(str(root.resolve()))
            if inside and dest.exists():
                continue
            if inside and any(str(dest).startswith(str((root / s).resolve())) for s in subpaths):
                continue
            placeholder = re.search(r"<|NNNN|^(X|path)(\.|$)", t)
            (warns if seeded.search(rel) or placeholder else fails).append(f"dead link {name(target)}: {name(rel)}")
        m = STAMP.match(text)
        if m or rel.endswith((".ru.md", ".uk.md")):
            en = root / re.sub(r"\.(ru|uk)\.md$", ".md", rel)
            if not m:
                fails.append(f"translation without stamp: {name(rel)}")
            elif not en.exists():
                warns.append(f"translation without English file: {name(rel)}")
            elif hashlib.sha256(en.read_bytes()).hexdigest()[:12] != m.group(1):
                fails.append(f"stale translation: {name(rel)}")

    if shutil.which("gitleaks"):
        with tempfile.TemporaryDirectory() as no_ignore:      # an empty folder: no .gitleaksignore applies
            r = subprocess.run(["gitleaks", "dir", str(root), "--config", str(HARNESS / ".gitleaks.toml"),
                                "--gitleaks-ignore-path", no_ignore, "--ignore-gitleaks-allow",
                                "--redact", "--no-banner"], capture_output=True, text=True)
        if r.returncode != 0:
            fails.append("gitleaks findings:\n" + r.stdout + r.stderr)
        gl = "gitleaks: 0 findings" if r.returncode == 0 else "gitleaks: FINDINGS"
    elif a.allow_missing_gitleaks:
        gl = "gitleaks: not installed here; run the scan again on the host before commit"
        warns.append(gl)
    else:
        gl = "gitleaks: not installed"
        fails.append("gitleaks not installed (fails closed; --allow-missing-gitleaks for a dry run only)")

    run = dict(l.split("=", 1) for l in (logs / "run.txt").read_text().splitlines() if "=" in l)
    report = [f"scan {a.target}: {len(files)} files, {len(fails)} failures, {len(warns)} warnings",
              f"run={run.get('run', '')} where={a.where}", gl, ""]
    report += ["FAIL " + f for f in fails] + ["warn " + w for w in warns]
    (logs / "scan.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report[:3] + report[4:][:80]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
