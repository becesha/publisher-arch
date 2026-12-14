# State of the harness

The development of the publisher harness. Written by the architect in the hub (`library/publisher`). The state of publishing lives in `project/STATE.md`. Rewritten whole. Last update: 2026-12-14 (v1.0.3).

## Where we are

v1.0.0, 2026-12-14: the harness and the kit's `.git/` and `.githooks/` are read-only in a publisher session (deny rules anchored to the root, sandbox mounts; renaming them fails); `engine/preflight.py` is the first host step: git configs read as files against an allowlist, kit hooks equal the seed, harness equal to the hub's library, kit committed. Scan, handoff and clone check hardened after two fresh reviews and two rechecks (hub private records). Canary 27 of 27; the engine reproduces the public `argumaxima-arch` v2.1.5 byte for byte.

v1.0.1, 2026-12-14 (final review M3, L1, L2): the config guard checks what git itself reads. `.git` must be a plain folder without `commondir`; the allowlist runs on `git config --list --show-origin` (system, global and environment config off; reading runs nothing), so include, `commondir` and `config.worktree` entries show their own origin and are refused; parser differences are gone. Kit hooks must match the seed in exec bits too, and a missing hooks folder fails. Canary 32 of 32; the review's `commondir` + `uploadpack` attack stops at preflight and never runs (measured in temp); the real working copy's configs pass. L5 (`notes.md` in `KIT_FILE_NAMES`) not taken: `notes.md` is a common public file name (the canary's own clean target has one), and its content still goes through the word scan.

v1.0.2, 2026-12-14: text only, after the stranger review of the first public copy (no blocker): the README names the three local pieces a new user adds (`upstream`, `CLAUDE.local.md`, `settings.local.json`) and says that hub records and versions before v1.0.2 are private; examples use a made-up target; the 16 `Write(...)` deny rules are gone, because Claude Code reported that they never match and that the `Edit(...)` rules beside them cover writes [measurement: Claude Code v2.1.332 startup warnings, 2026-12-14].

v1.0.3, 2026-12-14: the export's stage cleanup no longer stops on a `stage/<target>/.gitmodules` that the sandbox holds from an earlier dry run (a mount point: removing it fails). It is left in place, the export does not write into it (a write could land in `/dev/null` and look like success), and `.gitmodules` is marked `generated-host`, so the scan warns and the host commit step writes it. Canary 33 of 33; the new case fails on v1.0.2 (measured 2026-12-14).

## Open

- The seven public commits of the first case carry the owner's time zone (T9): known.

## Next

`publisher-arch` v1.0.2 is public (2026-12-14, stage 8 closed). Next: the first full release in a publisher session, with v1.0.3 installed in the owner's working copy; a public `publisher-arch` v1.0.3 only when the owner asks.

## Rejected, do not suggest again

- Josh and history-preserving mirrors: public history must start fresh.
- `git filter-repo` for releases: kept for incidents only.
- Claude committing, tagging or pushing public copies: the owner does it by hand (2026-12-13).
- Building dry runs inside `repos/`: the deny rules that keep Claude out of `repos/` also make it read-only for scripts; dry runs go to `stage/` (2026-12-13).
