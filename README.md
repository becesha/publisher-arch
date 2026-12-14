# publisher

**English** · [Українська](README.uk.md) · [русский](README.ru.md)

A Claude Code harness that turns a finished personal repository into a clean public copy: whitelist, fresh history, scans, a stranger's review, and a handoff file with the steps the owner does by hand. Claude prepares; the owner creates the GitHub repository, commits, pushes and makes it public.

Part of the [ArchMaxima](https://github.com/becesha/ArchMaxima) library; works on its own.

## How it works

```mermaid
flowchart LR
  src["personal repo<br/>(read at a tag)"] -->|git objects| export[engine/export.py]
  kit["project/<br/>private kit: targets, words, overlays, log"] --> export
  export --> copy["stage/&lt;name&gt;/<br/>dry-run copy"]
  copy --> scan[engine/scan.py]
  scan -->|pass| review["fresh review<br/>docs/review-prompt.md"]
  review --> handoff[engine/handoff.py]
  handoff --> owner(("owner, by hand:<br/>create repo, commit, push, public"))
  owner --> gh[(GitHub)]
  gh --> clone[engine/check_clone.py]
  agent["Claude: CLAUDE.md<br/>skills prepare, new-target"] -.runs.-> export
  settings[".claude/settings.json<br/>+ sandbox"] -. "no push, no commit,<br/>no edits in sources" .-> agent
```

## What is inside

| Path | What |
|---|---|
| `CLAUDE.md`, `.claude/` | the harness: rules, skills `prepare` and `new-target`, permissions |
| `engine/` | the scripts: export, scan, handoff, preflight, clone check, canary test ([README](engine/README.md)) |
| `docs/harness.md` | threat model: every threat with the mechanism that closes it |
| `docs/flows.md`, `docs/incident.md`, `docs/review-prompt.md` | the flows, the leak runbook, the stranger's review |
| `docs/acceptance.md` | acceptance criteria and the paper test |
| `docs/project/` | brief, context, sources, open questions |
| `project-seed/` | the empty private kit: config examples, licences, release log, a pre-push hook that refuses |

## Three places, three gits

```
<PUB>/                 this harness (Claude Code starts here)
├── project/           private kit, its own git, no remote, push refused   (git-ignored here)
├── stage/<name>/      dry-run copy that Claude builds and scans   (git-ignored here)
├── repos/<name>/      one public copy per target, its own git and GitHub remote; read-only for Claude   (git-ignored here)
└── checks/            throwaway clones for the clone check   (git-ignored here)
```

The harness holds nothing personal, which is why it can publish itself. Everything personal (which repositories, the private word list, public READMEs, the author identity) lives in `project/`.

## How to use it

```bash
git clone https://github.com/becesha/publisher-arch.git <PUB>
cd <PUB>
git config core.hooksPath .githooks          # secrets scan before every harness commit (needs gitleaks)
claude                                       # first session: Claude gives the commands that copy project-seed/ into project/
```

Three local pieces are yours to add, none of them in git: a remote `upstream` that points to your own private copy of this harness (`git remote add upstream <path>`; the host checks compare `engine/` with it, so code changed by a session never runs), `CLAUDE.local.md` with the real paths behind `<PUB>`, `<WORK>` and `<HUB>`, and `.claude/settings.local.json` made from `.claude/settings.local.example.json`.

Then fill `project/publisher.toml` (your GitHub noreply identity), `project/private-words.txt`, and one folder per target from `project/targets/_example/`. Ask "подготовь к публикации <name> <tag>" (the harness speaks Russian with its owner; adapt `CLAUDE.md` to your language).

## What is not here

My working records (the kit, release log, notes) are private by design: you see the mechanism, not my data. The same holds for the records of the hub this harness was built in: the docs cite hub ADRs and review findings (B1, M3, ...) by their IDs, and those files are private. Version numbers before v1.0.2 in the docs are internal; public history starts at v1.0.2.

## License

Code: Apache-2.0 (`LICENSE`). Texts: CC BY 4.0 (`LICENSE-docs`).
