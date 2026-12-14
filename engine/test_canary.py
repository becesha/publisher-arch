#!/usr/bin/env python3
"""Canary test of the engine (acceptance criterion 3). Touches nothing outside a temp folder.

Usage: python3 engine/test_canary.py

Builds a throwaway publisher root, kit (its own git) and source repositories in a temp folder:
  target "leaky": a planted private word, a personal path, a foreign email, a file
    whose name holds the word, and a tracked file left out of the manifest; the
    export must leave that file home and the scan must fail on each plant without
    printing the word.
  target "clean": the same layout without plants; the scan must pass, and a
    commit must carry only the configured identity with a UTC date.
  handoff gates: no handoff after a failed scan, for a scan older than the latest
    export, with an uncommitted or hidden (assume-unchanged) word-list change, or
    with a private word in the tag; a core.fsmonitor command or clean filter in
    the kit's git config never runs (git config is checked before other git calls);
    a .git/commondir pointing at another config, a .git file and an include are
    refused, and a command there never runs; a kit hook that differs from the
    seed, lost its exec bit or is missing is refused.
  target "secret" (only where gitleaks is installed): a token in the source, with
    the source's own .gitleaks.toml and .gitleaksignore allowlisting it; the scan
    must still fail.
Prints one line per expectation and exits 1 if any expectation is not met.
"""
import os
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
WORD = "zqcanaryword"          # made up; not a real private word
ID_NAME, ID_EMAIL = "Canary", "1+canary@users.noreply.github.com"
GIT_ENV = {"GIT_AUTHOR_NAME": "src", "GIT_AUTHOR_EMAIL": "src@example.com", "GIT_COMMITTER_NAME": "src",
           "GIT_COMMITTER_EMAIL": "src@example.com", "GIT_CONFIG_GLOBAL": os.devnull}


def run(*args, cwd=None, env=None):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


def commit_all(path, env, tag=None):
    cmds = [["git", "add", "-A"], ["git", "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "v1"]]
    if tag:
        cmds.append(["git", "tag", tag])
    for cmd in cmds:
        r = run(*cmd, cwd=path, env=env)
        assert r.returncode == 0, r.stderr


def make_source(path, files):
    path.mkdir(parents=True)
    for rel, text in files.items():
        (path / rel).write_text(text)
    env = {**os.environ, **GIT_ENV}
    run("git", "init", "-q", "-b", "main", cwd=path, env=env)
    commit_all(path, env, tag="v1.0.0")


def make_target(kit, name, src, manifest=None):
    d = kit / "targets" / name
    d.mkdir(parents=True)
    files = "manifest" if manifest else "all-tracked"
    (d / "target.toml").write_text(
        f'[source]\npath = "{src}"\nfiles = "{files}"\n\n[public]\nurl = "https://github.com/example/{name}.git"\n')
    if manifest:
        (d / "manifest.txt").write_text("".join(f"{m}\n" for m in manifest))


def main():
    results = []

    def expect(ok, what):
        results.append(ok)
        print(("pass " if ok else "FAIL ") + what)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        root, kit = tmp / "root", tmp / "root" / "project"
        kit.mkdir(parents=True)
        (kit / "publisher.toml").write_text(f'[identity]\nname = "{ID_NAME}"\nemail = "{ID_EMAIL}"\n')
        (kit / "private-words.txt").write_text(f"# canary\n{WORD}\n")
        make_source(tmp / "src-leaky", {
            "README.md": "# Demo\n",
            "word.md": f"Notes for {WORD.upper()} only.\n",
            "path.md": "Data in /" + "home/someone/projects/x\n",   # split: this file must pass its own scan
            "email.md": "Write to person" + "@private-mail.org\n",
            f"notes-{WORD}.md": "harmless text \u2014 leaky name, see [x](missing.md)\n",
            "unlisted.md": "never listed\n"})
        make_source(tmp / "src-clean", {"README.md": "# Demo\n", "notes.md": "Plain text, see example@example.com\n"})
        make_target(kit, "leaky", tmp / "src-leaky",
                    ["README.md", "word.md", "path.md", "email.md", f"notes-{WORD}.md"])
        make_target(kit, "clean", tmp / "src-clean", ["README.md", "notes.md"])
        env = {**os.environ, **GIT_ENV, "PUBLISHER_ROOT": str(root)}
        (kit / ".gitignore").write_text("log/\n")
        seed_hooks = ENGINE.parent / "project-seed" / ".githooks"
        shutil.copytree(seed_hooks, kit / ".githooks")
        run("git", "init", "-q", "-b", "main", cwd=kit, env=env)
        commit_all(kit, env)
        py = [sys.executable]

        def engine(script, *args):
            return run(*py, str(ENGINE / script), *args, env=env)

        r = engine("export.py", "leaky", "v1.0.0")
        expect(r.returncode == 0, "export of the leaky target runs")
        expect(not (root / "stage/leaky/unlisted.md").exists(), "a tracked file outside the manifest stays home")
        r = engine("scan.py", "leaky", "--allow-missing-gitleaks")
        expect(r.returncode == 1, "scan of the leaky target fails")
        expect("private word: word.md:1" in r.stdout, "planted private word caught (any case)")
        expect("/ho[m]e/': path.md:1" in r.stdout, "planted personal path caught")
        expect("email outside the allowed pattern: email.md:1" in r.stdout, "planted foreign email caught")
        expect("private word in a file or folder name: line" in r.stdout, "private word in a file name caught")
        expect(WORD not in r.stdout.lower(), "the report prints neither the word nor the file name holding it")

        (root / "stage/leaky/extra.md").write_text("hand edit\n")
        r = engine("scan.py", "leaky", "--allow-missing-gitleaks")
        expect("not in export list: extra.md" in r.stdout, "a hand-added file in the dry-run copy is caught")
        expect(not (root / "repos").exists(), "dry runs never write repos/")

        engine("export.py", "clean", "v1.0.0")
        r = engine("scan.py", "clean", "--allow-missing-gitleaks")
        expect(r.returncode == 0, "scan of the clean target passes")
        r = engine("handoff.py", "leaky", "--tag", "v1.0.0")
        expect(r.returncode != 0, "no handoff after a failed scan")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        h = (kit / "log/clean/handoff.md").read_text() if r.returncode == 0 else ""
        full = run("git", "rev-parse", "v1.0.0^{commit}", cwd=tmp / "src-clean", env=env).stdout.strip()
        expect(f"engine/export.py clean {full} --commit" in h and "push -u origin main v1.0.0" in h,
               "handoff after a passed scan names the full source commit and the push command")
        r = engine("handoff.py", "clean", "--tag", f"v1-{WORD}")
        expect(r.returncode != 0 and WORD not in (r.stdout + r.stderr).lower(),
               "no handoff for a private word in the tag, word not printed")
        with open(kit / "private-words.txt", "a") as f:
            f.write("another\n")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "uncommitted kit changes" in r.stderr,
               "no handoff with an uncommitted word-list change")
        run("git", "update-index", "--assume-unchanged", "private-words.txt", cwd=kit, env=env)
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "hidden from git status" in r.stderr,
               "no handoff when a word-list change is hidden with assume-unchanged")
        run("git", "update-index", "--no-assume-unchanged", "private-words.txt", cwd=kit, env=env)
        run("git", "checkout", "--", "private-words.txt", cwd=kit, env=env)
        proof = tmp / "fsmonitor-ran"
        hook = tmp / "fsmonitor.sh"
        hook.write_text(f"#!/bin/sh\ntouch {proof}\n")
        hook.chmod(0o755)
        run("git", "config", "core.fsmonitor", str(hook), cwd=kit, env=env)
        engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(not proof.exists(), "a core.fsmonitor command in the kit's git config does not run")
        run("git", "config", "--unset", "core.fsmonitor", cwd=kit, env=env)
        proof2 = tmp / "filter-ran"
        filt = tmp / "filter.sh"
        filt.write_text(f"#!/bin/sh\ntouch {proof2}\ncat\n")
        filt.chmod(0o755)
        run("git", "config", "filter.x.clean", str(filt), cwd=kit, env=env)
        (kit / ".gitattributes").write_text("*.txt filter=x\n")
        os.utime(kit / "private-words.txt", (1, 1))
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "is not allowed" in r.stderr and not proof2.exists(),
               "a clean filter in the kit's git config is refused before git runs, and never runs")
        run("git", "config", "--unset", "filter.x.clean", cwd=kit, env=env)
        (kit / ".gitattributes").unlink()
        # v1.0.1 (final review M3): git reads more than .git/config
        other = tmp / "other-git"
        run("git", "init", "-q", "--bare", str(other), env=env)
        proof3 = tmp / "commondir-ran"
        cmd = tmp / "commondir.sh"
        cmd.write_text(f"#!/bin/sh\ntouch {proof3}\n")
        cmd.chmod(0o755)
        run("git", "config", "-f", str(other / "config"), "core.fsmonitor", str(cmd), env=env)
        (kit / ".git/commondir").write_text(f"{other}\n")
        os.utime(kit / "private-words.txt", (1, 1))
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "commondir: exists" in r.stderr and not proof3.exists(),
               "a .git/commondir pointing at another config is refused, and its command never runs")
        (kit / ".git/commondir").unlink()
        (kit / ".git").rename(tmp / "kit-gitdir")
        (kit / ".git").write_text(f"gitdir: {tmp / 'kit-gitdir'}\n")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "not a plain folder" in r.stderr, "a .git file (gitdir: ...) is refused")
        (kit / ".git").unlink()
        (tmp / "kit-gitdir").rename(kit / ".git")
        run("git", "config", "-f", str(tmp / "inc.cfg"), "core.fsmonitor", str(cmd), env=env)
        run("git", "config", "include.path", str(tmp / "inc.cfg"), cwd=kit, env=env)
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "include.path is not allowed" in r.stderr
               and "inc.cfg" in r.stderr and not proof3.exists(),
               "an include is refused, and the included command never runs")
        run("git", "config", "--unset", "include.path", cwd=kit, env=env)
        (kit / ".githooks/pre-push").write_text("#!/bin/sh\nexit 0\n")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "differs from project-seed" in r.stderr,
               "a kit hook that differs from the seed is refused")
        shutil.copy2(seed_hooks / "pre-push", kit / ".githooks/pre-push")
        (kit / ".githooks/pre-push").chmod(0o644)
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "differs from project-seed" in r.stderr,
               "a kit hook without its exec bit is refused")
        shutil.rmtree(kit / ".githooks")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "differs from project-seed" in r.stderr, "a missing kit hooks folder is refused")
        shutil.copytree(seed_hooks, kit / ".githooks")
        engine("export.py", "clean", "v1.0.0")
        r = engine("handoff.py", "clean", "--tag", "v1.0.0")
        expect(r.returncode != 0, "no handoff when the passing scan is older than the latest export")

        (kit / "targets/clean/notes.md").write_text("a kit change after the review\n")
        commit_all(kit, env)
        r = engine("export.py", "clean", full, "--commit", "clean v1.0.0", "--tag", "v1.0.0")
        expect(r.returncode != 0 and "kit changed since the reviewed dry run" in r.stderr,
               "the host commit refuses when the kit changed after the dry run")
        engine("export.py", "clean", "v1.0.0")
        r = engine("export.py", "clean", full, "--commit", "clean v1.0.0", "--tag", "v1.0.0")
        expect(r.returncode == 0, "commit of the clean target runs")
        log = run("git", "log", "--format=%an <%ae>|%cn <%ce>|%ad|%cd", "--date=raw",
                  cwd=root / "repos/clean", env=env).stdout.strip()
        who = f"{ID_NAME} <{ID_EMAIL}>"
        expect(log.startswith(f"{who}|{who}|"), "public commit carries only the configured identity")
        expect(log.count(" +0000") == 2, "public commit dates are UTC")
        n = run("git", "rev-list", "--all", "--count", cwd=root / "repos/clean", env=env).stdout.strip()
        expect(n == "1", "public history is one commit, no source history")

        if shutil.which("gitleaks"):
            token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
            make_source(tmp / "src-secret", {
                "conf.py": f'TOKEN = "{token}"\n',
                ".gitleaks.toml": "[extend]\nuseDefault = true\n\n[allowlist]\npaths = ['conf.py']\n",
                ".gitleaksignore": "conf.py\n"})
            make_target(kit, "secret", tmp / "src-secret")
            engine("export.py", "secret", "v1.0.0")
            r = engine("scan.py", "secret")
            expect(r.returncode == 1 and "gitleaks findings" in r.stdout,
                   "a source's own gitleaks allowlist does not hide a token from the scan")
            expect(token not in r.stdout, "the scan report redacts the token")
        else:
            print("skip  gitleaks plant: gitleaks is not installed here")

        # v1.0.3: a stage .gitmodules the sandbox holds (a mount point: unlink fails) must not stop the export.
        # Simulated with a .gitmodules that cannot be removed; the real case is a sandbox mount.
        make_target(kit, "held", tmp / "src-clean")
        with open(kit / "targets/held/target.toml", "a") as t:
            t.write('\n[[submodule]]\npath = "lib/x"\nurl = "https://github.com/example/x.git"\ntarget = "clean"\n')
        locked = root / "stage/held/.gitmodules/locked"
        (locked / "f").parent.mkdir(parents=True)
        (locked / "f").write_text("x")
        locked.chmod(0o500)
        r = engine("export.py", "held", "v1.0.0")
        locked.chmod(0o700)
        srcs = (kit / "log/held/sources.txt").read_text() if (kit / "log/held/sources.txt").exists() else ""
        expect(r.returncode == 0 and "held by the sandbox" in r.stdout and ".gitmodules\tgenerated-host" in srcs,
               "a stage .gitmodules held by the sandbox is left in place; the host step writes it")

    print(f"canary: {sum(results)} of {len(results)} expectations met")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
