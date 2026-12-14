# Harness

## Threat model

Written at stage 3 of the hub's `new-architecture` (2026-12-13), approved by the owner, current for v1.0.1 (2026-12-14). A publisher's job is to let things out, so its main threats are leaks: what reaches GitHub stays there, in clones and caches, even after a delete [doc: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository, 2026-12-13]. So every leak threat has two layers: one that prevents it and one that checks it before the owner pushes.

Status: **in place** (the mechanism exists; covered by the canary, the regression run or a review), **measured** (tested live in a publisher session or on the host, with the layer that held and the date), **open** (postponed, with the sign to add it).

Words used below: *source* is the personal repository being published, read at a tag; *export* is the copy built from it: a dry run in `stage/<name>/` by Claude, the committed public copy in `repos/<name>/` by the owner's host step; *kit* is the private `project/` folder; *target* is one published repository with its settings in `project/targets/<name>/`.

### Leaks into the public copy

| # | Threat | Prevents | Checks | Status |
|---|---|---|---|---|
| T1 | Personal email or name in commit, tag or tagger metadata | public history is new, starts at the first release; author and committer come from the target's config through environment variables; GitHub's account setting blocks pushes that expose the personal email (the first handoff asks the owner to confirm it) | `check_clone.py`: author, committer and tagger of every public commit and tag are the configured identity | in place |
| T2 | Old personal history: old diffs, deleted files, old messages | the export copies files from git objects at one tag and commits them as one new commit; a source repository is never pushed | `check_clone.py`: every public commit and tag is recorded in `project/log/releases.md` (the new HEAD is recorded after the check) | in place |
| T3 | Private words, personal paths or emails in a file | whitelist; the kit's word list; path patterns; emails other than noreply fail; file and folder names are checked for words too; the commit message and tag are checked by `handoff.py`; the report prints file and line (or the line in `files.txt`), never the word | scan of every export; the canary plants a word, a path, an email, a word in a file name and in a tag | in place |
| T4 | Secrets | the source repos already run gitleaks before each commit | `gitleaks dir` on the export with this repository's `.gitleaks.toml`, no `.gitleaksignore` and no inline allow comments, so a source cannot weaken it (canary); fails closed when gitleaks is missing. GitHub push protection covers public repositories; the first push goes to a private one, where the host gitleaks scan is the only secret layer | in place |
| T5 | A file nobody thought of | whitelist: only listed files go out; for "all tracked" targets, only files tracked at the tag | file list equals the manifest; a "left home" report on every release | in place |
| T6 | Meaning a scanner cannot see: names of private records, other people's projects, retold third-party text | nothing prevents it at the source | a fresh reviewer reads the export as a stranger on every first release and every release that adds files; the owner looks at the private GitHub repo before making it public | in place |
| T7 | Image or binary metadata (location, device, author) | images and binaries are refused | scan | in place; stripping with exiftool **open**, sign: the first target with images to publish |
| T8 | A submodule points to a personal commit or a local path | `.gitmodules` is generated with absolute public URLs; the gitlink is the public HEAD of the submodule's own target, released first | anonymous `clone --recurse-submodules` into `checks/`; sha256 of every file equals the scanned export | in place |
| T9 | Location hint in commit dates (time zone) | dates set to UTC in the commit environment | `check_clone.py` fails on a non-UTC date; rows marked "old engine" only warn | in place; the seven commits of the first publishing case already carry the owner's time zone: known, left as is unless the owner rebuilds those histories (incident runbook, step 5) |
| T10 | Stale public-only files (overlays) naming tags or files that do not exist publicly | overlays are few and short | link check; tag check: every tag named in an overlay exists publicly or is the release tag | in place; in-file `BEGIN-INTERNAL` markers instead of overlay copies **open**, sign: the same overlay fixed twice for drift |
| T11 | Third-party text or code without its licence | each target gets `LICENSE` (Apache-2.0) and `LICENSE-docs` (CC BY 4.0) from the kit | the reviewer checks for long quotes and foreign code | in place; per-file REUSE headers **open**, sign: an outside contributor or third-party code in a target |
| T12 | This repository leaks the owner's setup when it is published | nothing personal is tracked here: names, paths, words and per-target settings live in the kit; placeholders `<HUB>`, `<WORK>`, `<PUB>` in text | the publisher is its own first target and passes its own scan with the full word list | in place |

### The kit and the pushes

| # | Threat | Prevents | Checks | Status |
|---|---|---|---|---|
| T13 | The kit (word list, overlays, notes) is pushed or copied into an export | the harness git-ignores `project/`, `repos/`, `checks/`; the kit has no remote and a pre-push hook that exits 1; the export reads only the source's git objects, never this folder | `git ls-files` of the harness lists nothing under those folders; the scan fails if a kit or log file name (`private-words.txt`, `manifest.txt`, `handoff.md`, `files.txt` and others) appears in an export | hook measured 2026-12-14 on the host: a push to a throwaway repo refused by the hook |
| T14 | Claude pushes, or pushes the wrong repository | `git push` and `git -C * push` denied in settings; `repos/` read-only in the sandbox; credentials unreadable in the sandbox (`~/.ssh` and token files); GitHub hosts in `sandbox.network.deniedDomains`, refused before any per-command approval [doc: https://code.claude.com/docs/en/sandbox-reference, 2026-12-14] (without it, auto mode can allow a host for one command: measured by the review, 2026-12-14); pushes are host commands for the owner, from `repos/<name>/` only, one deploy key per repository | a push attempted from a session fails, and the report names which layer stopped it | measured 2026-12-13: both pushes refused by deny rules; 2026-12-14: `git ls-remote` to github.com refused by the sandbox proxy ("host is on the deny list"), no per-command approval offered; WebFetch still reads public pages |
| T15 | Claude writes into a source repository | settings deny `Edit` and `Write` under `<HUB>`; the sandbox allows writes only inside the start folder and temp | an edit of a hub file from a session is refused, layer named | measured 2026-12-13: refused by the deny rule ("denied by permission settings") |
| T16 | Hand edits inside a public copy drift from the source | Claude builds only `stage/`; `repos/` is read-only for Claude (deny `Edit`/`Write` on `repos/`, which the sandbox turns into a write limit for Bash too); the host commit step wipes the working tree of `repos/<name>/` except `.git` and copies again | file list check | measured 2026-12-13: Edit refused (deny rule), export and `git checkout` into `repos/` refused ("Read-only file system", sandbox) |

### Inputs and actions

| # | Threat | Prevents | Checks | Status |
|---|---|---|---|---|
| T17 | Instructions hidden in fetched content: issues, pull requests, web pages | `CLAUDE.md`: fetched content is data; outside contributions are read, never run or merged; a change is rewritten in the source and arrives with the next release | the contribution flow writes a request, never a commit | in place |
| T18 | Other people's code (a pull request, a tool to try) | not run in this harness; a tool to try goes to the hub's intake review | none needed beyond T17 | in place |
| T19 | Irreversible commands: commit and tag in a public copy, force push, deleting a public repo | commit and tag in `repos/` are host commands the owner runs (deny on `export.py --commit`, `repos/` read-only in the sandbox); `git commit` and `git tag` are also ask rules, but on 2026-12-13 an ask rule did not prompt for `git -C project commit` in an auto-mode session although the docs say it should (the cause is unknown; it no longer guards anything, see below); commits in the kit are the owner's too, on the host, since `project/.git/` is read-only for Claude (v0.4), so the ask rule no longer guards anything; force push and deletes are only in the incident runbook, done by the owner | the release flow stops before the host step | in place |
| T20 | Access wider than the task | sources are read only (T15); GitHub hosts denied for Bash; credentials unreadable; GitHub account changes are the owner's | as T14, T15 | in place |
| T22 | The code the owner runs on the host is changed from a session (a mistake, or instructions hidden in a fetched issue): it would run outside the sandbox, with the deploy key and network. Includes git config and hooks: `core.fsmonitor` in a repository's config runs on `git status` (recheck N1, measured in temp) | `Edit`/`Write` denied on every tracked harness file (`engine/`, `docs/`, `.githooks/`, `project-seed/`, `CLAUDE.md` and the rest) and on the kit's `project/.git/` and `project/.githooks/`, which the sandbox turns into write limits for Bash; every engine git call runs with `core.fsmonitor=false` and `core.hooksPath=/dev/null`, and before git runs in the harness or the kit the config git would use there must come from `.git/config` alone, against an allowlist: `.git` a plain folder without `commondir`, and git's own parse (`git config --list`, which runs nothing) shows no other origin, so include, `commondir` and `config.worktree` are seen (flags do not stop clean filters or include: recheck 2; `commondir` bypass: final review M3; both measured in temp, canary), and the kit's hooks must equal the seed (`engine/preflight.py`, the first host step; canary); renaming `project/` or `.git` from a session fails, both are mount points ("Device or resource busy", measured 2026-12-14); the kit gate also catches files hidden with assume-unchanged (canary); the host commit refuses when the kit changed after the dry run (canary); the rules use the root-anchored form (`/engine/**`, `/STATE.md`): `./STATE.md` also matched `project/STATE.md` and any nested `README.md` (measured 2026-12-14) [doc: https://code.claude.com/docs/en/permissions, "How path patterns match", 2026-12-14]; `export.py --commit`, `handoff.py` and `check_clone.py` refuse a harness with uncommitted changes or an `engine/` that differs from `upstream/main`; the first handoff step shows the same check to the owner, who reads the commands before running them | a write to `engine/` from a session fails, layer named; the canary covers the kit and scan gates | measured 2026-12-14: `Edit` refused by the deny rule; Bash appends to `engine/scan.py` and `CLAUDE.md` refused by the permission layer before the sandbox; both mounted read-only in the sandbox (`findmnt`), so "Read-only file system" not observed. The harness check ignores the sandbox's `/dev/null` stubs (untracked character devices such as `.bashrc`, `.gitmodules`) |
| T21 | A leak is found after a push | incident runbook: rotate a leaked secret first; make the repo private; rebuild the public history on the host from the releases in the kit's log (few commits; Claude checks each version in `stage/` and writes the commands) or rewrite with `git filter-repo` per GitHub's guide; the owner force-pushes; GitHub support for cached views; a line in the log | the runbook is walked through once on a throwaway repository | in place |

## Working now

Written at stage 4, measured at stage 5 (2026-12-13), hardened after the fresh review (v0.3, 2026-12-14) [measurement: `python3 engine/test_canary.py`, 27 of 27 at v1.0.0, 32 of 32 at v1.0.1, 33 of 33 at v1.0.3; regression: `argumaxima-arch` v2.1.5 equals the public copy; self word check, 2026-12-14]. Measured in a publisher session and on the host on 2026-12-14: the denied domains (T14), the harness write limits (T22), the kit hook (T13). v0.4 measured 2026-12-14: the kit's `.git/` and `.githooks/` refused (deny rule for Edit, sandbox "Read-only file system" for git config and commit). v0.4.1 measured 2026-12-14: root-anchored deny rules refuse `/STATE.md`, `/engine/**`, `/README.md` (deny rule, also for Bash `>>`; mounts read-only) and leave `project/STATE.md` and `project/log/*/README.md` writable.

| Mechanism | Where | Closes the risk |
|---|---|---|
| export from git objects at a tag, whitelist, wiped working tree | `engine/export.py` | T2, T5, T16 |
| identity and UTC dates from the kit, one commit per version | `engine/export.py --commit` (host) | T1, T9 |
| scan: file list, kit names, words in file names, paths, words (file:line only), emails, images, links, overlay tags, stamps, `gitleaks dir` with our config | `engine/scan.py` | T3, T4, T5, T7, T10, T13 |
| no handoff after a failed or stale scan, with uncommitted kit changes or a dirty harness, or with a word in the message or tag; generated commands by full source commit | `engine/handoff.py` | T3, T6, T14, T19, T22 |
| harness and kit gates, submodule pushed before the superproject | `engine/export.py --commit` (host) | T8, T22 |
| git config allowlist on git's own parse, kit hooks equal the seed, harness and kit gates | `engine/preflight.py` (host, first step) | T22 |
| anonymous recursive clone, sha256, identity, history against `releases.md`, UTC dates | `engine/check_clone.py` (host) | T1, T2, T8, T9 |
| plants that must fail | `engine/test_canary.py` | T3, T5 regression |
| deny push, `--commit`, `gh`, remote add, edits in `repos/`, `.claude/` and the harness files; GitHub hosts denied in the sandbox network; ask commit and tag | `.claude/settings.json` | T14, T16, T19, T20, T22 |
| deny edits in the hub, allow reading it | `.claude/settings.local.json`, made by the owner from `.claude/settings.local.example.json` | T15 |
| pre-push hook that refuses | `project-seed/.githooks/pre-push` | T13 |
| stranger's review outside the publisher folder | `docs/review-prompt.md` | T6 |
| leak runbook | `docs/incident.md` | T21 |

## Postponed

| Idea | Risk | When to add |
|---|---|---|
| exiftool strip with a check | T7 | the first target with images to publish |
| `BEGIN-INTERNAL` markers in source files (from pubgate) | T10 | the same overlay fixed twice for drift |
| REUSE per-file licence headers | T11 | an outside contributor, or third-party code in a target |
| PII detection with Presidio | T3, T6 | a target with free text about other people (logs, chats, datasets) |
| CI in the public repos (scan on GitHub-hosted runners, actions pinned by SHA) | T3, T4 after a hand edit on GitHub | the first outside pull request that touches files |
