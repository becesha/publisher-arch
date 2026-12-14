# Brief

The publisher is the harness around one job: turning a finished personal repository into a clean public copy on GitHub. Marks: [owner] Max said it, [source] a document or a measurement says it, [Claude] interpretation.

## Goal

Take a finished, tagged personal repository (an AI architecture of the ArchMaxima hub, or the hub itself), copy only what may be public, remove everything personal, check it, and leave a public repository ready for the owner to push [owner, 2026-12-13].

## Why

- The hub builds everything personally, for one user, without thinking about how it looks to others (hub principle 9). Packaging for the public is a different job with different risks, so it gets its own harness [owner, 2026-12-13].
- The first publication (2026-12-12/13) was done by hand from the hub's private folder with two scripts. It worked, but the settings of each published repo lived inside the script, and publishing was hub work [source: the first case's notes, kept privately].
- The owner wants his work as an AI architect visible on GitHub [owner, 2026-12-12].

## For whom

The owner, Max, is the only user [owner]. The publisher's own repository will be public too (its first task is to publish itself), but it is designed for Max's workflow first; a stranger reading it should understand it, not necessarily reuse it as is [Claude, following hub principle 9].

## What success looks like

- A release is one command flow: a tag in a personal repo becomes one public commit and tag, scanned, reviewed when new files appear, with no hand edits in the public copy [owner, plan 2026-12-13].
- Nothing personal reaches GitHub: no personal email in commits, no old history, no private paths or words, no secrets [owner].
- The owner pushes; Claude never does [owner].
- The publisher's own repository holds nothing personal, so it can be published by itself [owner, 2026-12-13].

## Out of scope

- Building or changing the projects it publishes: a problem found in a source goes back to the hub as a request [Claude].
- Pushing, creating GitHub repositories, changing GitHub settings: the owner does these [owner].
- Continuous mirroring of every commit: only tagged releases go out [source: hub ADR 0009].
- Taking outside pull requests directly: they are read as proposals and rewritten in the personal repo [source: hub ADR 0009].
