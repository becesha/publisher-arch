---
name: new-target
description: Set up a new public target from a personal repository - survey the source for leaks, draft target.toml, manifest and overlay, settle the public name and open questions with Max, then hand over to prepare for the first version.
when_to_use: Max says "подготовь к публикации <name>" and project/targets/<name>/ does not exist yet.
argument-hint: "<source name or path>"
---

# new-target

Source: $ARGUMENTS. Read only: the source is never edited.

1. **Find the source** and its latest tag: `git -C <source> describe --tags --abbrev=0`; no tag: ask Max to tag a version in the hub first.
2. **Survey**, numbers only, never the matched words in chat:
   - history identities: `git -C <source> log --all --format='%ae %ce' | sort | uniq -c` (any personal email is why the public history starts fresh);
   - tracked files at the tag: `git -C <source> ls-tree -r --name-only <tag> | wc -l`;
   - personal paths and private words in tracked files: `git -C <source> grep -c -I -i -F -f "$PWD/project/private-words.txt" <tag>` and `git -C <source> grep -c -I -E '/ho[m]e/|/User[s]/' <tag>`;
   - images and binaries; licence files; files that name private records (`STATE.md`, checkpoints, `data/`).
3. **Draft** in `project/targets/<name>/`: `target.toml` (copy `project-seed/targets/_example/target.toml`), `manifest.txt` (whitelist; `files = "all-tracked"` only when every tracked file may be public), `overlay/README.md` (the public README: what it is, how to use it, what is private and not here), `notes.md` with the survey numbers.
4. **Ask Max** with options and one recommendation: the public name (a rename after publishing breaks links); what stays home; whether the README gets Russian and Ukrainian versions; anything the survey found.
5. **Show the files**, wait for "ок", then run `prepare` for the first version. Its handoff includes creating the GitHub repository and the deploy key.
