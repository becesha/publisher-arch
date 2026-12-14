"""Shared paths and config loading for the publisher engine.

The engine holds no names, paths or words: everything per target lives in the
private kit, `project/` (threat T12 in docs/harness.md).

Layout, relative to the publisher root (the folder Claude Code starts in):
  project/publisher.toml            identity and scan settings shared by every target
  project/targets/<name>/target.toml one target: source, files, submodules, language rules
  project/targets/<name>/manifest.txt  whitelist, when files = "manifest"
  project/targets/<name>/overlay/   public-only files copied over the export
  project/licenses/                 licence files added to every target (unless licenses = false)
  project/private-words.txt         one word per line, never exported
  project/scan-allow.txt            "path<TAB>reason": file exempt from path and word checks
  project/log/<name>/               files, sources, left-home, scan reports of the last run
  stage/<name>/                     dry-run copy, no git: Claude builds and scans here
  repos/<name>/                     the public copy, its own git; written only by the owner's commit step
  checks/                           throwaway clones for the clone check

PUBLISHER_ROOT overrides the root (used by the canary test).

HARNESS is the folder this code lives in. On the host the owner runs this code
outside the sandbox, so it must be the committed library version: commands that
run on the host refuse a dirty harness (harness_problems, review finding B1).
"""
import os
import re
import stat
import subprocess
import sys
import tomllib
from pathlib import Path

HARNESS = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("PUBLISHER_ROOT", HARNESS))
KIT = ROOT / "project"
REPOS = ROOT / "repos"
STAGE = ROOT / "stage"   # dry runs land here: repos/ stays read-only for Claude (sandbox, deny rules)
CHECKS = ROOT / "checks"

DEFAULT_ALLOWED_EMAIL = r"(^git@github\.com$|@users\.noreply\.github\.com|noreply@anthropic\.com|@example\.(com|org|net))$"
KIT_FILE_NAMES = {"private-words.txt", "scan-allow.txt", "target.toml", "publisher.toml", "releases.md",
                  "manifest.txt", "handoff.md", "files.txt", "sources.txt", "left-home.txt", "run.txt", "scan.txt"}
PATH_PATTERNS = [r"/ho[m]e/", r"/User[s]/", r"[A-Za-z]:\\User[s]\\"]   # [m], [s]: so this file does not match itself
KIT_GATED = ["private-words.txt", "scan-allow.txt", "publisher.toml", "targets", "licenses"]


def die(msg):
    sys.exit(f"publisher: {msg}")


# Every git call runs with these (core.fsmonitor runs on status, hooks on commit; recheck N1,
# 2026-12-14). They do not stop clean filters or include: the config allowlist below does.
SAFE_GIT = ["git", "--no-pager", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
            "-c", "core.untrackedCache=false"]


# SAFE_GIT does not stop every config key that runs code (clean filters, include, ext:: remotes;
# recheck 2, 2026-12-14). So before git runs in the kit or the harness, their git config must hold
# only these keys; the kit's hooks must equal project-seed/.githooks.
CONFIG_ALLOWED = {"user.name", "user.email", "core.repositoryformatversion", "core.filemode", "core.bare", "core.logallrefupdates",
                  "core.hookspath", "core.ignorecase", "core.precomposeunicode", "core.symlinks"}
CONFIG_ALLOWED_SUB = {"remote": {"url", "fetch"}, "branch": {"remote", "merge"}}
_checked = set()


def config_problems(repo):
    """Check the git config git itself would use in <repo>, before any other git call there.

    v1.0.1 (final review M3, 2026-12-14): v1.0.0 read .git/config as a file, but git reads more:
    a .git file or link or .git/commondir point it at another config, and the hand parser differed
    from git's (L1). Now .git must be a plain folder without commondir, and git parses the config:
    `git config --list` with no system, global or environment config reads and runs nothing; it
    follows include, commondir and config.worktree, so every entry must come from .git/config itself
    and carry an allowed key. An empty config.worktree is normal: the Claude Code sandbox leaves one
    in every .git it mounts (measured 2026-12-14), and git reads it only with
    extensions.worktreeConfig, which is not an allowed key."""
    d = Path(repo).absolute() / ".git"
    if d.is_symlink() or not d.is_dir():
        what = "missing" if not os.path.lexists(d) else "not a plain folder"
        return [f"{d}: {what} (git would read another repository's config); the owner checks it by hand"]
    probs = [f"{d / n}: exists (git would read config from elsewhere); the owner removes it by hand"
             for n in ("commondir",) if os.path.lexists(d / n)]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        r = subprocess.run(["git", "--no-pager", f"--git-dir={d}", "config", "--list", "-z", "--show-scope", "--show-origin"],
                           env=env, capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return probs + [f"{d}: reading its git config timed out"]
    if r.returncode != 0:
        return probs + [f"{d}: git cannot read its config: {r.stderr.decode(errors='replace').strip()}"]
    own = f"file:{d / 'config'}"
    parts = r.stdout.decode(errors="replace").split("\0")
    for scope, origin, entry in zip(parts[0::3], parts[1::3], parts[2::3]):
        name, _, value = entry.partition("\n")
        section, _, rest = name.partition(".")
        sub, _, key = rest.rpartition(".")
        where = f"{d / 'config'}: {section}{'.' + repr(sub) if sub else ''}.{key}"
        if scope != "local" or origin != own:
            probs.append(f"{where} comes from {origin} ({scope}), not from .git/config; the owner removes it by hand")
        elif not sub and name in CONFIG_ALLOWED:
            if key == "hookspath" and value != ".githooks":
                probs.append(f"{where} must be .githooks")
        elif sub and key in CONFIG_ALLOWED_SUB.get(section, ()):
            if key == "url" and ("::" in value or value.startswith("-")):
                probs.append(f"{where}: remote url with a transport helper")
        else:
            probs.append(f"{where} is not allowed (it could run code); the owner removes it by hand")
    return probs


def hooks_problems():
    """The kit's hooks folder must equal the seed, names, bytes and exec bits (the hook refuses
    every push); a missing folder is a problem too (final review L2, 2026-12-14)."""
    seed, kit = HARNESS / "project-seed" / ".githooks", KIT / ".githooks"

    def files(d):
        return {p.name: (p.read_bytes(), os.access(p, os.X_OK)) for p in d.iterdir()} if d.is_dir() else None

    a, b = files(seed), files(kit)
    if a is None:
        return ["project-seed/.githooks is missing in the harness"]
    if a == b:
        return []
    return ["project/.githooks differs from project-seed/.githooks (content, exec bit or missing): restore it on the host"]


def _guard(cwd):
    here = Path(cwd).resolve()
    if here in _checked or here not in (KIT.resolve(), HARNESS, ROOT.resolve()):
        return
    probs = config_problems(here) + (hooks_problems() if here == KIT.resolve() else [])
    if probs:
        die("refusing to run git:\n  " + "\n  ".join(probs))
    _checked.add(here)


def git(*args, cwd, env=None):
    _guard(cwd)
    r = subprocess.run([*SAFE_GIT, *args], cwd=cwd, env=env, capture_output=True)
    if r.returncode != 0:
        die(f"git {' '.join(args)} failed in {cwd}:\n{r.stderr.decode()}")
    return r.stdout


def load_publisher():
    f = KIT / "publisher.toml"
    if not f.exists():
        die(f"missing {f}: copy project-seed/ into project/ first")
    return tomllib.loads(f.read_text())


def load_target(name):
    d = KIT / "targets" / name
    f = d / "target.toml"
    if not f.exists():
        die(f"unknown target {name!r}: no {f}")
    cfg = tomllib.loads(f.read_text())
    cfg["_dir"] = d
    src = Path(cfg["source"]["path"]).expanduser()
    if not (src / ".git").exists():
        die(f"source of {name} is not a git repository: {src}")
    cfg["_src"] = src
    return cfg


def log_dir(name):
    d = KIT / "log" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def lines(path):
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]


def _run(args, cwd):
    assert args[0] == "git"
    _guard(cwd)
    return subprocess.run([*SAFE_GIT, *args[1:]], cwd=cwd, capture_output=True, text=True)


def _sandbox_stub(status_line):
    """The Claude Code sandbox mounts /dev/null over paths it hides (.bashrc, .gitmodules, ...): inside a
    session they show as untracked character devices. They are not changes (measured 2026-12-14)."""
    if not status_line.startswith("?? "):
        return False
    p = HARNESS / status_line[3:].strip('"')
    try:
        return stat.S_ISCHR(p.lstat().st_mode)
    except OSError:
        return False


def harness_problems():
    """The harness the owner runs on the host must be committed and equal the hub's library (B1).

    Skipped when PUBLISHER_ROOT points elsewhere (the canary's temp root)."""
    if ROOT.resolve() != HARNESS:
        return []
    st = _run(["git", "status", "--porcelain", "--untracked-files=all"], HARNESS)
    if st.returncode != 0:
        return ["the harness folder is not a git repository"]
    probs = []
    changed = [l for l in st.stdout.splitlines() if not _sandbox_stub(l)]
    if changed:
        probs.append("uncommitted changes in the harness (changes come from the hub's library only):\n" + "\n".join(changed))
    if _run(["git", "rev-parse", "--verify", "-q", "upstream/main"], HARNESS).returncode == 0:
        if _run(["git", "diff", "--no-ext-diff", "--quiet", "upstream/main", "--", "engine", ".gitleaks.toml", ".githooks"],
                HARNESS).returncode != 0:
            probs.append("engine/ differs from upstream/main, the hub's library: run `git fetch upstream` "
                         "and `git merge upstream/main`, or find out who changed it")
    return probs


def kit_problems():
    """Word list, allow list, identity, targets and licences must be committed in the kit (M3):
    the owner's kit commit is the approval of a change to them."""
    st = _run(["git", "status", "--porcelain", "--", *KIT_GATED], KIT)
    if st.returncode != 0:
        return ["the kit project/ is not a git repository"]
    probs = []
    if st.stdout.strip():
        probs.append("uncommitted kit changes (" + ", ".join(l[3:] for l in st.stdout.splitlines()) +
                     "): the owner reviews and commits them on the host first "
                     "(git -C project diff --no-ext-diff; git -C project commit -am ...)")
    flagged = _run(["git", "ls-files", "-v", "--", *KIT_GATED], KIT).stdout.splitlines()
    hidden = [l[2:] for l in flagged if l[:1].islower() or l[:1] == "S"]
    if hidden:
        probs.append("kit files hidden from git status (assume-unchanged or skip-worktree): " + ", ".join(hidden))
    return probs


def kit_head():
    r = _run(["git", "rev-parse", "--short", "HEAD"], KIT)
    return r.stdout.strip() if r.returncode == 0 else "none"


def text_leaks(text, priv):
    """Private word or personal path in a short text (commit message, tag name): kinds only, never the word."""
    low = text.lower()
    out = []
    if any(w in low for w in priv):
        out.append("private word")
    if any(re.search(p, text) for p in PATH_PATTERNS):
        out.append("personal path")
    return out
