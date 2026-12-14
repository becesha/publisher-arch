# 0001. A separate publisher architecture

Date: 2026-12-13. Status: accepted. Decided by: the owner, in the hub's project chat.

## Context

The hub builds everything for one user, its owner, without thinking about how it looks to others (hub principle 9). The first publication (2026-12-12/13) was done from the hub's private folder with two scripts; it worked, but the per-repository settings lived inside the script and publishing was hub work.

## Decision

Publishing is its own architecture: a harness repository in the hub's library, with a working copy outside the hub. It reads finished personal repositories at a tag and never edits them; problems in a source go back to the hub as requests.

## Consequences

- The hub stays personal; the publisher carries the public concerns.
- One more working copy to keep up to date (`git fetch upstream --tags`).

## Rejected

- Keep publishing as hub work: mixes the two roles; the hub would need access to the public copies every time.
- Wait for 5 to 10 cases, as the conductor's instructions said: the owner started it with two published repositories; the engine was already proven.
