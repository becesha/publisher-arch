# Open questions

A closed question is struck through with a link to the decision or record that closed it.

| # | Question | What closes it | Status |
|---|---|---|---|
| 1 | ~~Does the sandbox let a publisher session read source repositories outside its start folder with `git -C`, without a prompt each time?~~ | measured 2026-12-13 in an auto-mode session: yes ([harness.md](../harness.md), T15); Default mode not measured | closed |
| 2 | ~~Can the export write `.gitmodules` from the sandbox?~~ | measured 2026-12-13: yes in `stage/`; the fallback to the host step stays ([harness.md](../harness.md), T8) | closed |
| 3 | ~~Is the `project/` pre-push hook enough, or should `project/` also get a deny rule for `git -C project push`?~~ | hook plus deny rule plus the sandbox network ([harness.md](../harness.md), T13, T14) | closed |
| 4 | Public name of this repository: `publisher-arch` (owner accepted the recommendation 2026-12-13) | first release, stage 8 | decided; renaming after the first public release breaks links |
| 5 | In-file `BEGIN-INTERNAL` markers instead of whole overlay copies | sign: the same overlay fixed twice for drift | postponed |
| 6 | ~~Why did the ask rule `Bash(git -C * commit *)` not prompt in two auto-mode sessions (2026-12-13), when the docs say ask rules prompt in every mode?~~ | no longer matters: since v0.4 Claude cannot write `project/.git/`, so every commit is the owner's on the host ([harness.md](../harness.md), T19); the cause stays unknown (hub misses.md) | closed by design |
| 7 | ~~Do the `Edit`/`Write` deny rules on the harness files become sandbox write limits for Bash?~~ | measured 2026-12-14: `Edit` refused by the deny rule; `echo >> engine/scan.py` and `>> CLAUDE.md` refused by the permission layer before the sandbox ran; `findmnt` shows both mounted read-only in the sandbox ([harness.md](../harness.md), T22) | closed |
| 8 | ~~Does `sandbox.network.deniedDomains` for GitHub also block WebFetch, which the contribution flow uses?~~ | measured 2026-12-14: `git ls-remote` refused by the sandbox proxy (403, host on the deny list), no approval offered; WebFetch of a public GitHub page works (HTTP 200) ([harness.md](../harness.md), T14) | closed |
| 9 | ~~Do the deny rules on `project/.git/**` and `project/.githooks/**` become sandbox write limits for Bash?~~ | measured 2026-12-14: `git -C project config` and `commit` fail with "Read-only file system" ([harness.md](../harness.md), T22) | closed |
| 10 | ~~Do root-anchored deny rules still block the harness files and leave kit files with the same names writable?~~ | measured 2026-12-14: yes ([harness.md](../harness.md), T22) | closed |
