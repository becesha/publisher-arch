# Context

## Environment

- The owner's PC runs Linux; Claude Code runs there with the OS sandbox for Bash (writes only inside the start folder and temp, no network by default) [source: hub settings, measured 2026-12-07].
- Working copy: `<PUB>/`, a folder outside the hub (its real path, like `<HUB>` and `<WORK>`, is kept in the git-ignored `CLAUDE.local.md`, because the folder name itself is on the private word list), a clone of this repository with the hub's `library/publisher` as `upstream` (hub ADR 0001). Claude Code starts there.
- Two repositories (hub ADR 0007): this harness outside; the private kit in `project/` with its own git and no remote. Public repositories sit in `repos/<name>/`, each a separate git with its GitHub remote; `checks/` holds throwaway clones. Both are git-ignored by the harness.
- Source repositories are read, never written: the hub at `<HUB>` and its `library/<name>/` repositories, through `git -C <src> ls-tree` and `git show` at a tag.
- Tools: `git`, `python3`, `gitleaks` on the host. Versions are measured, not stored: `git --version`, `python3 --version`, `gitleaks version`.
- Push: one SSH deploy key per public repository with write access, bound by `git config core.sshCommand` inside each `repos/<name>/`; no account-wide token [source: hub ADR 0009].

## Constraints

- Claude never pushes and never creates GitHub repositories; `git push` is denied in settings. Git writes in public repositories (commit, tag) are host commands the owner runs [owner].
- The sandbox stubs files named `.gitmodules` in the start folder (seen 2026-12-04 in the hub); inside `stage/` the export writes it (measured 2026-12-13), and the host step writes it otherwise. A later session finds the `.gitmodules` of an earlier dry run held by the sandbox; since v1.0.3 the export leaves it in place instead of stopping (canary).
- Every file in git is English (hub ADR 0008); the main README of each public repository also gets Russian and Ukrainian versions [owner, 2026-12-13].
- Nothing personal in this repository: names, paths, private words and per-target settings live in `project/` only, because this repository is published too [owner, 2026-12-13].

## Earlier attempts and what they taught

The first publication of the hub and its CV/C++ harness, [argumaxima-arch](https://github.com/becesha/argumaxima-arch) (2026-12-12/13), done from the hub's private folder. Lessons [source: the first case's notes, kept privately]:

- The biggest leak was commit metadata, not file contents: every old commit carried the personal email. Fresh public history is mandatory.
- Reading files from git objects at a tag, never the working tree, keeps uncommitted edits out.
- A whitelist beats a blacklist: a file nobody listed stays home.
- A submodule in a public superproject must point to the public commit hash and an absolute URL.
- A scanner checks words; only a fresh reviewer reading as a stranger checks meaning (names of private records, retold third-party text).
- Overlays (public-only READMEs) drift: they named tags that did not exist publicly.
- Texts written about publishing name private things most often: the last hub dry run failed the scan on one private word in the publishing ADR, and the scan held.
- Git writes from a remote device shell left a lock file; git writes belong on the host.
