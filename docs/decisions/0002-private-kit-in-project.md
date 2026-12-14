# 0002. Everything personal lives in the private kit

Date: 2026-12-13. Status: accepted. Decided by: the owner (plan approval).

## Context

The publisher is published too. Its engine, rules and docs must therefore hold no names, paths, private words or per-target settings. The first publication kept the word list in the hub's private folder, away from what gets pushed.

## Decision

Two gits (hub ADR 0007): the harness outside; the private kit in `project/` (git-ignored by the harness, no remote, a pre-push hook that refuses). The engine reads every setting from the kit (`publisher.toml`, `targets/<name>/target.toml`); public copies sit in `repos/` as separate gits.

## Consequences

- The word list now sits next to the public copies. Safe because the export reads only the sources' git objects, never this folder; the scan fails on a kit file name inside a copy; the kit cannot be pushed.
- Paths on the owner's PC appear only as placeholders in tracked text (`<HUB>`, `<WORK>`, `<PUB>`); the working copy's folder name is itself a private word.

## Rejected

- Word list in the hub's private folder: the publisher would need a path into the hub's private zone.
- Settings in the engine (as in the first case): the engine could not be published.
