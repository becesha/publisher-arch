---
name: prepare
description: Prepare a public copy of an existing target at a tag - export, scan, diff against the last public commit, fresh review when files were added, and a handoff file with the steps Max does by hand (create repo, commit, push, make public, clone check).
when_to_use: Max says "подготовь к публикации <name> <tag>" or "новая версия <name>" and project/targets/<name>/ exists. Not for a new target (use new-target).
argument-hint: "<target> <tag>"
---

# prepare

Target and tag: $ARGUMENTS. You stop at the handoff: Max commits, pushes and makes it public by hand.

1. **Read** `project/targets/<target>/notes.md`, the last lines of `project/log/releases.md`, and `target.toml`. The tag must exist in the source: `git -C <source> rev-parse <tag>^{commit}`. Submodule targets (`[[submodule]]`) must be published at the version this target will point to; if not, prepare them first.
2. **Export, dry run:** `python3 engine/export.py <target> <tag>` builds `stage/<target>/`; `repos/` is read-only for you. Note the counts and the "left home" list: a new file in a whitelisted folder is either added to the manifest (Max decides) or stays home.
3. **Scan:** `python3 engine/scan.py <target> --tag <public tag>`. On failure: say which check and which file and line, never the private word itself; find where the text comes from (`project/log/<target>/sources.txt`: `source@...`, `overlay`, `license`); propose the fix (a hub request for the source, an overlay edit shown to Max, or a `scan-allow.txt` line with a reason); nothing else goes on until the scan passes.
4. **Diff** against the last public copy, if there is one: `diff -rq --exclude=.git repos/<target> stage/<target>`. Summarize for Max: added, changed, removed files.
5. **Fresh review** if this is the first publication or files were added: give Max `docs/review-prompt.md` filled with the target name and path; wait for the reviewer's report; fix what it finds (step 3 rules) and rerun 2 to 4.
6. **Handoff:** `python3 engine/handoff.py <target> --tag <public tag> [--message "<subject>"]`. The default message is "<target> <tag>"; for the first publication propose "<target>: first public release". It refuses when the passing scan is not of the latest dry run, when the harness is not the committed library version, when the kit has uncommitted word-list, allow-list, identity, target or licence changes (ask Max to review and commit them: his kit commit is the approval), or when the message or tag holds a private word or path.
7. **Report in Russian:** what will be published (counts, notable changes), scan and review results, and the path of `project/log/<target>/handoff.md`. Write the decision lines in `project/targets/<target>/notes.md`.
8. **After Max says it is pushed:** the clone check result (his, from the handoff) goes into one line of `project/log/releases.md`; update `project/STATE.md`; give Max the kit commit as two host commands: first `cd <PUB> && python3 engine/preflight.py --configs-only && git -C project status --short && git -C project diff --no-ext-diff` (he reads every change and new file), then, after reading, `git -C <PUB>/project -c core.fsmonitor=false add -A && git -C <PUB>/project commit -m "<target> <tag> released"` (you cannot write `project/.git`).

Never: run `export.py --commit`, or any git command that writes in `repos/`; edit a file in `repos/` or `stage/` by hand, or the harness (`engine/`, `docs/`, `CLAUDE.md` and the rest: Max runs this code on the host, so it changes only in the hub); quote a private word.
