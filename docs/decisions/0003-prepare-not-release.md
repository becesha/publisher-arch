# 0003. The publisher prepares; the owner releases

Date: 2026-12-13. Status: accepted. Decided by: the owner.

## Context

Commits, tags, pushes and visibility changes in a public repository are irreversible once seen. In the first case, git writes from a remote shell left a lock file, and GitHub actions need the owner's account.

## Decision

Claude builds and scans the copy and writes a handoff (`engine/handoff.py`): the steps with generated commands, labelled browser or host. The owner creates the repository, makes the deploy key, runs the commit step (which scans again), pushes, looks, makes it public, runs the clone check. Settings deny `git push`, `export.py --commit` and `gh`; GitHub hosts are denied in the sandbox network and credentials are unreadable.

## Consequences

- No credential ever reaches Claude; one deploy key per repository.
- The owner spends a few minutes per release; the handoff keeps it to copy and paste.

## Rejected

- Claude commits and the owner only pushes (the first case's split): the owner wants every irreversible step in his hands.
- A GitHub token for automation: reaches every repository of the account.
