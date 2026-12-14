# Dead ends

Append only. Without a concrete symptom a dead end is useless: the next session will try the same thing.

Entry format: `## [date] what was tried | symptom: what happened | why: cause if known | instead: what to do`.

## [2026-12-13] dry runs built inside `repos/` | symptom: "Read-only file system" | why: the `Edit`/`Write` deny rules on `repos/` become sandbox write limits for every Bash command | instead: dry runs in `stage/`, only the host commit step writes `repos/`

## [2026-12-14] deny rules written as `Edit(./STATE.md)` | symptom: `project/STATE.md` and an overlay `README.md` refused too | why: a `./name` rule matched the name in subfolders | instead: root-anchored `/STATE.md`

## [2026-12-14] the git config guard read `.git/config` as a file with its own parser | symptom: a `.git/commondir` to another config passed the guard and `git fetch` ran its `uploadpack` (final review M3, measured in temp); a `.git` file passed too | why: git reads more files than `.git/config`, and a hand parser differs from git's | instead: `.git` a plain folder without `commondir`, and the allowlist runs on `git config --list --show-origin` with system, global and environment config off (v1.0.1)

## [2026-12-14] refusing any `.git/config.worktree` | symptom: the real working copy failed preflight | why: the Claude Code sandbox leaves an empty `config.worktree` in every `.git` it mounts | instead: let git's parse decide: git reads it only with `extensions.worktreeConfig`, which the allowlist refuses, and its entries show another origin
